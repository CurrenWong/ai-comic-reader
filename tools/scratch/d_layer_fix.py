# -*- coding: utf-8 -*-
"""修正 D 层：①修试验1的留一 bug（应按文件排除自身，不是按索引）②给 P0-5 的 79 个人物
   加上"标签传播"（最近邻未命名 → 取它的最近命名锚点），看身份覆盖率能提多少。"""
import io
import json
import os
import sys
import types
import importlib.machinery
from collections import Counter, defaultdict

if 'torchaudio' not in sys.modules:
    try:
        import torchaudio  # noqa
    except Exception:
        _m = types.ModuleType('torchaudio')
        _m.__spec__ = importlib.machinery.ModuleSpec('torchaudio', None)
        _m.__version__ = '2.6.0'
        sys.modules['torchaudio'] = _m

import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy')
hidx = {f: i for i, f in enumerate(hf)}
ident = {}
for p, v in T['person'].items():
    for e in v['entries']:
        ident[e['file']] = p
anchors = [(e['file'], p, hidx[e['file']]) for p, v in T['person'].items()
           for e in v['entries'] if e['file'] in hidx]
lab_idx = np.array([i for _, _, i in anchors])
lab_name = np.array([p for _, p, _ in anchors])
print('已命名锚点 %d 条' % len(anchors))

# ---------- 试验1（修正版）：候选池=其余已命名锚点，按文件排除自身 ----------
def leave_one_out_labeled():
    ok = tot = 0
    per = defaultdict(lambda: [0, 0])
    for f, p, i in anchors:
        mask = np.array([hf[j] != f for j in lab_idx])
        pool = lab_idx[mask]
        names = lab_name[mask]
        if not len(pool):
            continue
        s = H[i] @ H[pool].T
        j = int(np.argmax(s))
        pred = names[j]
        tot += 1
        per[p][1] += 1
        if pred == p:
            ok += 1
            per[p][0] += 1
    print('\n=== 试验1（修正版）：只在已命名锚点里留一检索 ===')
    print('  总体：%d/%d = %.1f%%' % (ok, tot, 100 * ok / max(1, tot)))
    for p, (a, b) in per.items():
        print('    %-4s %2d/%-2d = %.0f%%' % (p, a, b, 100 * a / max(1, b)))
    return ok / max(1, tot)


# ---------- 全库最近邻 + 标签传播（真正该用的方法）----------
def nn_propagate(qvec, qfile=None):
    """返回 (身份, 相似度, 证据路径)。证据：'直连'(最近邻已命名) 或 '传播'(最近邻未命名→其最近命名锚点)"""
    s = H @ qvec
    order = np.argsort(-s)
    for j in order[:5]:
        if qfile and hf[j] == qfile:
            continue
        nn = hf[j]
        if nn in ident:
            return ident[nn], float(s[j]), '直连:' + os.path.basename(nn)
        s2 = H[j] @ H[lab_idx].T
        k = int(np.argmax(s2))
        return ident.get(hf[lab_idx[k]]), float(s2[k]), '传播:%s→%s' % (
            os.path.basename(nn), os.path.basename(hf[lab_idx[k]]))
    return None, 0.0, '无'


acc1 = leave_one_out_labeled()

# 留一验证「全库最近邻+传播」
ok = tot = 0
per = defaultdict(lambda: [0, 0])
for f, p, i in anchors:
    lab, sim, why = nn_propagate(H[i], qfile=f)
    tot += 1
    per[p][1] += 1
    if lab == p:
        ok += 1
        per[p][0] += 1
print('\n=== 试验2：全库最近邻 + 标签传播（留一验证）===')
print('  总体：%d/%d = %.1f%%' % (ok, tot, 100 * ok / max(1, tot)))
for p, (a, b) in per.items():
    print('    %-4s %2d/%-2d = %.0f%%' % (p, a, b, 100 * a / max(1, b)))

# ---------- 用新方法重跑 P0-5 的 79 个人物 ----------
from transformers import AutoProcessor, SiglipModel
proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
model = SiglipModel.from_pretrained('google/siglip-base-patch16-224')
model.eval()
FIN = json.load(io.open('data/tmp/pilot5/final.json', encoding='utf-8'))


def embed(imgs):
    inp = proc(images=imgs, return_tensors='pt')
    with torch.no_grad():
        v = model.get_image_features(**inp)
        if not torch.is_tensor(v):
            v = v.pooler_output
    v = v / v.norm(dim=-1, keepdim=True)
    return v.numpy().astype('float32')


import torch
imgs, metas = [], []
for r in FIN:
    for p in r['persons']:
        imgs.append(Image.open(p['head_path']).convert('RGB'))
        metas.append((r['tag'], p))
emb = embed(imgs)
stat = Counter()
dist = Counter()
for (tag, p), v in zip(metas, emb):
    lab, sim, why = nn_propagate(v)
    p['identity_prop'] = lab
    p['identity_prop_sim'] = round(sim, 3)
    p['identity_prop_why'] = why
    stat['人物总数'] += 1
    if lab:
        stat['有身份'] += 1
        dist[lab] += 1
    else:
        stat['无身份'] += 1
    if p.get('identity'):
        stat['旧方法有身份'] += 1
    if p.get('identity') and lab:
        stat['两法一致'] += 1
        stat['两法都一致且相同' if p['identity'] == lab else '两法不一致'] += 1
print('\n=== P0-5 的 %d 个人物：旧方法 vs 加传播后 ===' % stat['人物总数'])
for k, v in stat.items():
    print('  %-14s %d' % (k, v))
print('  身份分布：%s' % dict(dist))
json.dump({'acc_labeled_pool_leave_one_out': acc1,
           'acc_full_nn_propagation': ok / max(1, tot),
           'per_char_propagation': {p: a / max(1, b) for p, (a, b) in per.items()},
           'pilot5_with_propagation': {'total': stat['人物总数'],
                                       'with_identity': stat['有身份'],
                                       'rate': stat['有身份'] / max(1, stat['人物总数']),
                                       'dist': dict(dist)}},
          io.open('data/tmp/d_layer_ceiling.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
json.dump(FIN, io.open('data/tmp/pilot5/final.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n写出 data/tmp/d_layer_ceiling.json')
