# -*- coding: utf-8 -*-
"""S2d 给切出来的头判身份 —— 正式管线版（**SigLIP 最近邻 top3 均值 + 诚实门限**）。

⚠️ 2026-11-26 修正。历史教训（我必须写下来，否则会重犯）：
  · 用**质心**或**簇心**当原型 → 召回只有 50%（质心 τ=0.88: 召回 50.2%），
    且簇心会"吸走"已知角色（用户看到的"已知角色被分进簇里"就是这个原因）。
  · 用 μ/σ 标准化 + z≥0.30 当门限 → 等价于原始相似度 0.948，召回只剩 38%。
  · 曾经报过的 92% 是**自比渗漏**（查询自己进了自己的 top-3，cos=1.0 抬满分数）→ 已撤回。

正确做法（229 条严格留一实测）：
  统计量 = **该类锚点的 top3 余弦均值**（查询若属于该类则剔除自身）
  门限   = **原始相似度 τ=0.90** → 判出 205/229，精度 97.2%，召回 89.5%
  τ=0.93 → 精度 99.4%，召回 67.2%（要"几乎不出错"时用）
  簇只在已知侧不过关时**兜底**，绝不参与竞争。
  错分集中在 老君↔无限（人眼复核对，见 docs/FINDINGS.md）。

输入：--heads（默认 data/heads.jsonl）+ --truth（默认 data/truth_final.json，唯一权威锚点）
     嵌入缓存 data/tmp/emb_siglipbasepatch16224.npy/.json，缺的头图**增量补算并写回缓存**
输出：--out（默认 data/head_identity.jsonl）+ <out>.summary.json
"""
import argparse
import io
import json
import os
import sys
import types
import importlib.machinery
from collections import Counter

os.environ.setdefault('HF_HUB_OFFLINE', '0')
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
os.makedirs(os.path.join(ROOT, 'data', 'tmp'), exist_ok=True)

if 'torchaudio' not in sys.modules:            # 环境里没有的音频栈，给个替身
    try:
        import torchaudio  # noqa
    except Exception:
        _m = types.ModuleType('torchaudio')
        _m.__spec__ = importlib.machinery.ModuleSpec('torchaudio', None)
        _m.__version__ = '2.6.0'
        sys.modules['torchaudio'] = _m

HEADS = os.path.join(ROOT, 'data', 'heads.jsonl')
TRUTH = os.path.join(ROOT, 'data', 'truth_final.json')
EMB_PREFIX = os.path.join(ROOT, 'data', 'tmp', 'emb_siglipbasepatch16224')
OUT = os.path.join(ROOT, 'data', 'head_identity.jsonl')
MODEL = 'google/siglip-base-patch16-224'


def load_emb(prefix):
    import numpy as np
    np_, js_ = prefix + '.npy', prefix + '.json'
    if os.path.exists(np_) and os.path.exists(js_):
        files = json.load(io.open(js_, encoding='utf-8'))
        H = np.load(np_).astype('float32')
        if len(files) == len(H):
            return files, H
    return [], None


def save_emb(prefix, files, H):
    import numpy as np
    np.save(prefix + '.npy', H)
    json.dump(files, io.open(prefix + '.json', 'w', encoding='utf-8'), ensure_ascii=False)


def embed_paths(paths, files, H, prefix):
    """增量补算：只编码缓存里没有的头图，归一化后 append 回缓存。"""
    import numpy as np
    import torch
    from PIL import Image
    from transformers import AutoProcessor, SiglipModel
    todo = [p for p in paths if p not in set(files)]
    if not todo:
        return files, H
    miss = [p for p in todo if not os.path.exists(p)]
    if miss:                                   # 文件不在（被清/改名）→ 跳过，不整脚本崩
        print('  ⚠️ 跳过 %d 个不存在的头图（例：%s）' % (len(miss), miss[0]))
        todo = [p for p in todo if os.path.exists(p)]
    if not todo:
        return files, H
    proc = AutoProcessor.from_pretrained(MODEL)
    model = SiglipModel.from_pretrained(MODEL)
    model.eval()
    out = []
    for i in range(0, len(todo), 16):
        ims = [Image.open(p).convert('RGB') for p in todo[i:i + 16]]
        inp = proc(images=ims, return_tensors='pt')
        with torch.no_grad():
            v = model.get_image_features(**inp)
            if not torch.is_tensor(v):
                v = v.pooler_output
        v = v / v.norm(dim=-1, keepdim=True)
        out.append(v.numpy().astype('float32'))
    new = np.vstack(out)
    H2 = new if H is None else np.vstack([H, new])
    files2 = list(files) + todo
    print('  增量补算嵌入 %d 张（缓存 %d → %d）' % (len(todo), len(files), len(files2)))
    save_emb(prefix, files2, H2)
    return files2, H2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--heads', default=HEADS)
    ap.add_argument('--truth', default=TRUTH)
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--tau', type=float, default=0.90,
                    help='判为已知角色的门限（原始相似度；0.90=召回89.5%/精度97.2%）')
    ap.add_argument('--clusters', help='可选：未知簇心 .npy（已知侧不过关时兜底）')
    ap.add_argument('--no-embed', action='store_true', help='不补算缺失嵌入（只跑缓存内的）')
    ap.add_argument('--emb', default=EMB_PREFIX,
                    help='嵌入缓存前缀（默认 data/tmp/emb_siglipbasepatch16224）')
    a = ap.parse_args()

    import numpy as np
    rows = [json.loads(l) for l in io.open(a.heads, encoding='utf-8') if l.strip()]
    heads = []
    for r in rows:
        for h in r['heads']:
            if h.get('file'):
                heads.append({'file': h['file'], 'page': r['page'], 'panel': r['panel'],
                              'desc': h.get('desc'), 'score_yolo': h.get('score')})
    print('头 %d 个（来自 %d 格）' % (len(heads), len(rows)))

    T = json.load(io.open(a.truth, encoding='utf-8'))
    ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
    CHARS = sorted({str(p) for p in T['person']})

    files, H = load_emb(a.emb)
    # 头图 + 锚点都要有嵌入（锚点缺失也补算，别依赖旧缓存）
    head_files = [h['file'] for h in heads]
    need = head_files + [f for f in ident if f not in set(head_files)]
    if not a.no_embed:
        files, H = embed_paths(need, files, H, a.emb)
    hidx = {f: i for i, f in enumerate(files)}
    miss = [h['file'] for h in heads if h['file'] not in hidx]
    if miss:
        print('  ⚠️ %d 张无嵌入，跳过（--no-embed？）' % len(miss))

    IDX = {c: np.array([hidx[f] for f in files if ident.get(f) == c])
           for c in CHARS if any(ident.get(f) == c for f in files)}
    print('锚点池：%s（共 %d）' % ({c: len(v) for c, v in IDX.items()},
                                 sum(len(v) for v in IDX.values())))
    CL = np.load(a.clusters) if (a.clusters and os.path.exists(a.clusters)) else None

    def top3(i, c, self_lab):
        """该类锚点的 top3 余弦均值；i 属于该类时剔除自身（留一）。"""
        V = H[IDX[c]] @ H[i]
        if self_lab and int(i) in set(IDX[c].tolist()):
            k = IDX[c].tolist().index(int(i))
            V = np.delete(V, k)
        return float(np.sort(V)[-3:].mean()) if len(V) else -1.0

    out, stat = [], Counter()
    for h in heads:
        if h['file'] not in hidx:
            continue
        i = hidx[h['file']]
        truth = ident.get(h['file'])
        sc = {c: top3(i, c, bool(truth)) for c in CHARS}
        b = max(sc, key=sc.get)
        rec = dict(h, char=None, best=b, score=round(sc[b], 4), decision='unknown',
                   cluster=None)
        if sc[b] >= a.tau:
            rec['char'], rec['decision'] = b, 'known'
            stat['判出'] += 1
        else:
            if CL is not None:
                rec['cluster'] = int((CL @ H[i]).argmax())
                rec['decision'] = 'cluster'
            stat['未过关'] += 1
        if truth:                                  # 用真值表头做自检（严格留一）
            stat['自检'] += 1
            if sc[b] >= a.tau and b == truth:
                stat['自检-判对'] += 1
            elif sc[b] >= a.tau and b != truth:
                stat['自检-串角色'] += 1
                stat['错:' + truth + '->' + b] += 1
        else:
            if rec['decision'] == 'known':
                stat['新认出'] += 1
        out.append(rec)
    with io.open(a.out, 'w', encoding='utf-8') as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    print('\n=== 结果（τ=%.2f）===' % a.tau)
    print('  已知角色判出 %d ｜ 未过关 %d（%s）'
          % (stat['判出'], stat['未过关'],
             '归簇' if CL is not None else '未知'))
    print('  新认出（不在真值表） %d：%s'
          % (stat['新认出'], dict(Counter(r['char'] for r in out
                                        if r['decision'] == 'known'
                                        and r['file'] not in ident))))
    n = stat['自检']
    if n:
        ok, bad = stat['自检-判对'], stat['自检-串角色']
        print('  自检（真值表 %d 条，严格留一）：判对 %d (%.1f%%)、'
              '串角色 %d (%.1f%%)、精度 %.1f%%'
              % (n, ok, 100 * ok / n, bad, 100 * bad / n,
                 100 * ok / max(1, ok + bad)))
        for k in sorted(stat, key=lambda x: -stat[x]):
            if k.startswith('错:'):
                print('     %s %d' % (k, stat[k]))
    json.dump({'tau': a.tau, 'n_heads': len(out), 'stat': dict(stat)},
              io.open(a.out + '.summary.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('写出 %s（%d 条）+ .summary.json' % (os.path.relpath(a.out, ROOT), len(out)))


if __name__ == '__main__':
    main()
