# -*- coding: utf-8 -*-
"""三编码器对比评估（复用已算好的 tagger 特征）+ 角色标签实证。"""
import io
import json
import os
import sys
import time

import numpy as np
import torch
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
try:
    import stub_torchaudio  # noqa
except Exception:
    pass

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
SIG2 = r'D:\hf_cache\models_local\siglip2-large-384'
torch.set_num_threads(os.cpu_count() or 8)

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[en['file'].replace('\\', '/')] = p
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
lab = [k for k in heads if k in who]
y = np.array([who[k] for k in lab])
lab_saved = json.load(io.open('data/tmp/feat_eva02_tagger.json', encoding='utf-8'))
assert lab_saved == lab, '样本顺序不一致'

FT = np.load('data/tmp/feat_eva02_tagger.npy')
LT = np.load('data/tmp/logits_eva02_tagger.npy')
print('tagger 特征 %s 已就绪' % (FT.shape,))

# ---- SigLIP-L/384（该仓库实为 v1 架构） ----
if not os.path.exists('data/tmp/emb_sigliplarge384.npy'):
    from transformers import AutoImageProcessor, SiglipModel
    proc = AutoImageProcessor.from_pretrained(SIG2)
    m = SiglipModel.from_pretrained(SIG2).eval()
    E = []
    t0 = time.time()
    with torch.no_grad():
        for i in range(0, len(lab), 8):
            imgs = [Image.open(k).convert('RGB') for k in lab[i:i + 8]]
            inp = proc(images=imgs, return_tensors='pt')
            v = m.get_image_features(**inp)
            if not torch.is_tensor(v):
                v = v.pooler_output if hasattr(v, 'pooler_output') else v[0]
            v = v / v.norm(dim=-1, keepdim=True)
            E.append(v.numpy())
            if i % 40 == 0:
                print('  siglipL %d/%d %.0fs' % (i, len(lab), time.time() - t0), flush=True)
    E2 = np.vstack(E)
    np.save('data/tmp/emb_sigliplarge384.npy', E2)
    json.dump(lab, io.open('data/tmp/emb_sigliplarge384.json', 'w', encoding='utf-8'),
              ensure_ascii=False)
    print('SigLIP-L/384 完成 %s，%.0fs' % (E2.shape, time.time() - t0))
E2 = np.load('data/tmp/emb_sigliplarge384.npy')

# ---- 基线 SigLIP-B ----
e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
Xb = np.array([e[idx[k]] for k in lab])

from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

loo = LeaveOneOut()


def run(X, name, C=0.05):
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    pred = cross_val_predict(make_pipeline(StandardScaler(),
                                           LogisticRegression(max_iter=5000, C=C)),
                              Xn, y, cv=loo)
    acc = float((pred == y).mean())
    per = {p: float((pred[y == p] == p).mean()) for p in PEOPLE}
    pc = []
    for tr, te in loo.split(Xn):
        cen = {p: Xn[tr][y[tr] == p].mean(0) for p in PEOPLE if (y[tr] == p).any()}
        cen = {p: v / np.linalg.norm(v) for p, v in cen.items()}
        s = {p: float(Xn[te[0]] @ v) for p, v in cen.items()}
        pc.append(max(s, key=s.get))
    pca = float((np.array(pc) == y).mean())
    print('%-24s 逻辑回归 %5.1f%%  类中心 %5.1f%%   ' % (name, acc * 100, pca * 100)
          + ' '.join('%s %.0f%%' % (p, per[p] * 100) for p in PEOPLE), flush=True)
    return {'name': name, 'acc': acc, 'centroid': pca, 'per': per}


print('\n=== 编码器对比（159 样本留一） ===')
res = [run(Xb, 'SigLIP-B/16-224 基线')]
res.append(run(FT, 'WD-tagger EVA02-L'))
PT = 1 / (1 + np.exp(-LT))
PTl = np.log(PT + 1e-6)
res.append(run(PTl, 'WD-tagger 标签后验'))
res.append(run(E2, 'SigLIP-L/16-384'))
res.append(run(np.hstack([Xb / np.linalg.norm(Xb, axis=1, keepdims=True),
                           FT / np.linalg.norm(FT, axis=1, keepdims=True)]),
                'SigLIP-B + EVA02 融合'))
res.append(run(np.hstack([FT / np.linalg.norm(FT, axis=1, keepdims=True),
                           E2 / np.linalg.norm(E2, axis=1, keepdims=True)]),
                'EVA02 + SigLIP-L 融合'))
json.dump(res, io.open('data/tmp/encoder_cmp.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---- 角色标签实证 ----
TAG = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3\selected_tags.csv'
tags = []
for r in io.open(TAG, encoding='utf-8').read().splitlines()[1:]:
    p = r.split(',')
    tags.append((p[1], int(p[2])))
ch = [i for i, (n, c) in enumerate(tags) if c == 4]
print('\n=== 角色标签命中 ===')
pm_all = PT.mean(axis=0)
for i in sorted(ch, key=lambda i: -pm_all[i])[:12]:
    print('   %-42s 均值后验 %.4f' % (tags[i][0], pm_all[i]))
print('\n--- 各人最强角色标签 ---')
for p in PEOPLE:
    pm = PT[y == p].mean(axis=0)
    idxs = sorted(ch, key=lambda i: -pm[i])[:5]
    print('   %-4s %s' % (p, '  '.join('%s=%.3f' % (tags[i][0][:24], pm[i])
                                      for i in idxs)))
names = [t[0] for t in tags]
for k in ['wuxian_(the_legend_of_luoxiaohei)', 'luo_xiaohei']:
    if k in names:
        j = names.index(k)
        print('\n   %s: %s' % (k, '  '.join('%s=%.3f' % (p, PT[y == p, j].mean())
                                         for p in PEOPLE)))
print('\n--- 通用外观标签（各类别 top6，看能否补上"额带/发色"这类判别） ---')
for cat, name in [(0, 'general'), (2, 'copyright'), (1, 'artist'), (3, 'meta')]:
    ids = [i for i, (n, c) in enumerate(tags) if c == cat]
    if not ids:
        continue
    pm = PT.mean(axis=0)
    print('   [%s]' % name)
    for i in sorted(ids, key=lambda i: -pm[i])[:8]:
        print('      %-34s %.4f' % (tags[i][0], pm[i]))
