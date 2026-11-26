# -*- coding: utf-8 -*-
"""S2d 给切出来的头判身份 —— 正式管线版（默认口径 = 现行，可切换更强口径）。

⚠️ 历史教训（留着防重犯）：
  · 质心/簇心当原型 → 召回只有 50%，且会"吸走"已知角色。
  · 类内 μ/σ + z≥0.30 当门限 → 等价原始相似度 0.948，召回只剩 38%。
  · 曾报的 92% 是自比渗漏（查询自己进了自己的 top-3）→ 已撤回。
  · 任何覆盖/准确率必须**严格留一**。

口径（`--scorer`）：
  top3      （**默认，与历史一致**）SigLIP 原始相似度的类内 top3 均值，门限 `--tau`
  whiten    头图库 PCA 白化后取类内 top3 均值，门限 = 负样本 FPR 分位
  ensemble  SigLIP+CLIP+DINOv2 各自白化、按类内负样本分布标准化后平均（z）

实测（真值表内部交叉反例：正=该角色／负=其余角色）：宏平均 AUC top3 0.932 → whiten 0.970
→ ensemble 0.976；用户确认的 9 张非五人负样本：top3 误报 1/9，whiten 0/9。

注意：真值表里的每个键都是一"类"，包括 **未知角色**（用户确认的非五人桶）。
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

if 'torchaudio' not in sys.modules:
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
EMB_MODELS = {'clip': 'clipvitbasepatch32', 'dino': 'dinov2small'}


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


def embed_paths(paths, files, H, prefix, model_name):
    import numpy as np
    import torch
    from PIL import Image
    from transformers import AutoProcessor, SiglipModel
    todo = [p for p in paths if p not in set(files)]
    if not todo:
        return files, H
    miss = [p for p in todo if not os.path.exists(p)]
    if miss:
        print('  ⚠️ 跳过 %d 个不存在的头图（例：%s）' % (len(miss), miss[0]))
        todo = [p for p in todo if os.path.exists(p)]
    if not todo:
        return files, H
    proc = AutoProcessor.from_pretrained(model_name)
    model = SiglipModel.from_pretrained(model_name)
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
    if H is not None and new.shape[1] != H.shape[1]:
        print('  ⚠️ 维度不符（缓存 %d vs 新算 %d）→ 不写回缓存' % (H.shape[1], new.shape[1]))
        return files, H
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
    ap.add_argument('--tau', type=float, default=0.90, help='top3+raw 口径的门限')
    ap.add_argument('--scorer', choices=['top3', 'whiten', 'ensemble'], default='top3')
    ap.add_argument('--thr-mode', choices=['raw', 'quantile'], default=None)
    ap.add_argument('--fpr', type=float, default=0.05, help='quantile 门限的假阳性率')
    ap.add_argument('--whiten-dim', type=int, default=256)
    ap.add_argument('--emb-dir', default=os.path.join(ROOT, 'data', 'tmp'))
    ap.add_argument('--clusters', help='可选：未知簇心 .npy（不过关时兜底）')
    ap.add_argument('--no-embed', action='store_true')
    ap.add_argument('--emb', default=EMB_PREFIX)
    a = ap.parse_args()
    if a.thr_mode is None:
        a.thr_mode = 'raw' if a.scorer == 'top3' else 'quantile'

    import numpy as np
    rows = [json.loads(l) for l in io.open(a.heads, encoding='utf-8') if l.strip()]
    heads = []
    for r in rows:
        for h in r['heads']:
            if h.get('file'):
                heads.append({'file': h['file'], 'page': r['page'], 'panel': r['panel'],
                              'desc': h.get('desc'), 'score_yolo': h.get('score')})
    T = json.load(io.open(a.truth, encoding='utf-8'))
    ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
    CHARS = sorted({str(p) for p in T['person']})
    print('头 %d 个（%d 格）｜ 类 %s ｜ 口径 %s/%s'
          % (len(heads), len(rows), CHARS, a.scorer, a.thr_mode))

    need = ['siglip'] if a.scorer == 'top3' else ['siglip', 'clip', 'dino']
    E = {}
    for mk in need:
        pre = a.emb if mk == 'siglip' else os.path.join(a.emb_dir, 'emb_%s' % EMB_MODELS[mk])
        files, H = load_emb(pre)
        if mk == 'siglip' and not a.no_embed:
            files, H = embed_paths([h['file'] for h in heads] +
                                   [f for f in ident if f not in {h['file'] for h in heads}],
                                   files, H, pre, MODEL)
        elif not a.no_embed:
            # 辅助模型（CLIP 512 维 / DINOv2 384 维）不补算：编码器不同，混算会毁缓存。
            # 缺的图在集成时自动跳过（只对存在的模型取平均）。
            todo = [h['file'] for h in heads
                    if h['file'] not in set(files) and os.path.exists(h['file'])]
            if todo:
                print('  ⚠️ %s 缓存缺 %d 张（辅助模型不补算，集成时跳过）' % (mk, len(todo)))
        if H is None:
            print('  ✗ %s 无缓存' % mk)
            continue
        Hn = H / (np.linalg.norm(H, axis=1, keepdims=True) + 1e-9)
        E[mk] = (files, Hn)
        print('  %-6s 缓存 %d 张' % (mk, len(files)))
    fx, Hn = E['siglip']
    H = Hn
    pos_in_sig = {f: i for i, f in enumerate(fx)}
    # 各模型缓存长度不同（如 3419 / 3415）→ 按**文件路径**对齐到公共坐标，缺的留 NaN
    COMMON = []
    seen = set()
    for mk in E:
        for f in E[mk][0]:
            if f not in seen:
                seen.add(f)
                COMMON.append(f)
    pos_in = {f: i for i, f in enumerate(COMMON)}

    def to_common(arr, mk):
        out = np.full(len(COMMON), np.nan, 'float32')
        for j, f in enumerate(E[mk][0]):
            out[pos_in[f]] = arr[j]
        return out

    # ---------- 各类的分数矩阵（全向量化）：S[mk][c] = 每个头对类 c 的类内 top3 均值 ----------
    def build_scores(mk, whitened=False, k=3):
        files_m, Hm = E[mk]
        if whitened:
            mu = Hm.mean(0, keepdims=True)
            Xc = Hm - mu
            U, Sg, Vt = np.linalg.svd(Xc, full_matrices=False)
            kk = min(a.whiten_dim, Vt.shape[0])
            Wm = (Vt[:kk] / (Sg[:kk, None] / np.sqrt(len(Xc)) + 1e-9)).T
            A = Xc @ Wm
            A = A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
        else:
            A = Hm
        pim = {f: i for i, f in enumerate(files_m)}
        S = {}
        for c in CHARS:
            js = [pim[f] for f in files_m if ident.get(f) == c]
            if not js:
                S[c] = np.full(len(files_m), -1.0, 'float32')
                continue
            sim = A @ A[js].T                      # N × n_c
            for f in files_m:                      # 留一：该类锚点自身置 -1
                if ident.get(f) == c and f in pim:
                    sim[pim[f], js.index(pim[f])] = -1
            S[c] = np.sort(sim, -1)[:, -k:].mean(1)
        return S, files_m

    print('\n计算分数矩阵...')
    if a.scorer == 'top3':
        S, _fm = build_scores('siglip', False)
        score_of = {c: to_common(S[c], 'siglip') for c in CHARS}
        GATE = {c: a.tau for c in CHARS}
    elif a.scorer == 'whiten':
        S, _fm = build_scores('siglip', True)
        score_of = {c: to_common(S[c], 'siglip') for c in CHARS}
        GATE = {}
        for c in CHARS:
            negs = [score_of[c][pos_in[f]] for f, t in ident.items()
                    if t != c and f in pos_in and not np.isnan(score_of[c][pos_in[f]])]
            GATE[c] = float(np.quantile(negs, 1 - a.fpr)) if negs else a.tau
    else:
        Zsum = {c: np.zeros(len(COMMON), 'float32') for c in CHARS}
        Zcnt = {c: np.zeros(len(COMMON), 'float32') for c in CHARS}
        for mk in E:
            Sm, _fm2 = build_scores(mk, True)
            for c in CHARS:
                S_common = to_common(Sm[c], mk)
                negs = np.array([S_common[pos_in[f]] for f, t in ident.items()
                                 if t != c and f in pos_in and not np.isnan(
                                     S_common[pos_in[f]])], dtype=float)
                mu, sd = (negs.mean(), negs.std() + 1e-9) if len(negs) else (0.0, 1.0)
                zc = (S_common - mu) / sd
                ok = ~np.isnan(zc)
                Zsum[c][ok] += zc[ok]
                Zcnt[c][ok] += 1
            print('    %s 完成' % mk)
        score_of = {c: np.where(Zcnt[c] > 0, Zsum[c] / np.maximum(Zcnt[c], 1), np.nan)
                    for c in CHARS}
        GATE = {}
        for c in CHARS:
            negs = [score_of[c][pos_in[f]] for f, t in ident.items()
                    if t != c and f in pos_in and not np.isnan(score_of[c][pos_in[f]])]
            GATE[c] = float(np.quantile(negs, 1 - a.fpr)) if negs else 0.0
    print('  门限：%s' % {c: round(GATE[c], 4) for c in CHARS})
    CL = np.load(a.clusters) if (a.clusters and os.path.exists(a.clusters)) else None

    # ---------- 逐头判定 ----------
    out, stat = [], Counter()
    for h in heads:
        f = h['file']
        if f not in pos_in:
            continue
        i = pos_in[f]
        truth = ident.get(f)
        sc = {c: float(score_of[c][i]) for c in CHARS if not np.isnan(score_of[c][i])}
        if not sc:
            continue
        b = max(sc, key=sc.get)
        rec = dict(h, char=None, best=b, score=round(sc[b], 4), thr=round(GATE[b], 4),
                   scorer=a.scorer, decision='unknown', cluster=None)
        if sc[b] >= GATE[b]:
            rec['char'], rec['decision'] = b, 'known'
            stat['判出'] += 1
        else:
            if CL is not None:
                rec['cluster'] = int((CL @ H[pos_in_sig[f]]).argmax())
                rec['decision'] = 'cluster'
            stat['未过关'] += 1
        if truth:
            stat['自检'] += 1
            if rec['decision'] == 'known' and b == truth:
                stat['自检-判对'] += 1
            elif rec['decision'] == 'known' and b != truth:
                stat['自检-串角色'] += 1
                stat['错:' + truth + '->' + b] += 1
        else:
            if rec['decision'] == 'known':
                stat['新认出'] += 1
        out.append(rec)
    with io.open(a.out, 'w', encoding='utf-8') as fh:
        for r in out:
            fh.write(json.dumps(r, ensure_ascii=False) + '\n')

    print('\n=== 结果（%s／%s%s）==='
          % (a.scorer, a.thr_mode, (' τ=%.2f' % a.tau) if a.thr_mode == 'raw' else ''))
    print('  已知角色判出 %d ｜ 未过关 %d（%s）' % (stat['判出'], stat['未过关'],
                                              '归簇' if CL else '未知'))
    print('  新认出 %d：%s' % (stat['新认出'],
                            dict(Counter(r['char'] for r in out
                                         if r['decision'] == 'known' and r['file'] not in ident))))
    n = stat['自检']
    if n:
        ok, bad = stat['自检-判对'], stat['自检-串角色']
        print('  自检（%d 条，严格留一）：判对 %d (%.1f%%)、串角色 %d (%.1f%%)、精度 %.1f%%'
              % (n, ok, 100 * ok / n, bad, 100 * bad / n, 100 * ok / max(1, ok + bad)))
        for k2 in sorted(stat, key=lambda x: -stat[x]):
            if k2.startswith('错:'):
                print('     %s %d' % (k2, stat[k2]))
    json.dump({'scorer': a.scorer, 'thr_mode': a.thr_mode, 'tau': a.tau, 'fpr': a.fpr,
               'gate': {c: GATE[c] for c in CHARS}, 'n_heads': len(out),
               'stat': dict(stat)},
              io.open(a.out + '.summary.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('写出 %s（%d 条）' % (os.path.relpath(a.out, ROOT), len(out)))


if __name__ == '__main__':
    main()
