# -*- coding: utf-8 -*-
"""诊断模式 3（73 张）到底是不是一个人：
① 特征标签分布是否单峰（胡须这类特征若有明显双峰 → 混着两种人）
② 在这 73 张内部再切一刀，看子群大小
③ 对照组：用已知的单一角色（老君 40 张 / 清凝 83 张）做同样诊断
"""
import io
import json
import os
from collections import Counter

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    tag_ids.append(r.split(',')[1])
tidx = {t: i for i, t in enumerate(tag_ids)}
e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
Xb = np.array([e[idx[h]] for h in heads])
Xe = np.load('data/tmp/emb_eva02_r224.npy')
ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
eidx = {k: i for i, k in enumerate(ef)}
Xe = np.array([Xe[eidx[h]] for h in heads])
norm = lambda A: A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
X = np.hstack([norm(Xb), norm(Xe)])
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = os.path.basename(en['file'].replace('\\', '/'))
        if k in hidx:
            who[k] = p
modes = json.load(io.open('data/tmp/modes.json', encoding='utf-8'))
m3 = [x for x in modes[2]['files'] if x in hidx]

from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist


def diag(files, label):
    I = [hidx[x] for x in files]
    Z = X[I]
    S = Z @ Z.T
    iu = np.triu_indices(len(files), 1)
    coh = float(np.median(S[iu]))
    lb = fcluster(linkage(pdist(Z / np.linalg.norm(Z, axis=1, keepdims=True),
                                metric='cosine'), method='average'),
                  t=0.18, criterion='distance')
    sizes = sorted(Counter(lb).values(), reverse=True)[:6]
    mus = P[I, tidx['mustache']]
    bands = [int((mus >= 0.5).sum()), int(((mus >= 0.2) & (mus < 0.5)).sum()),
             int((mus < 0.2).sum())]
    col = P[I, tidx['colored_skin']]
    print('  %-22s %3d 张  内聚 %.3f  内部再切(0.18)最大几群 %s'
          % (label, len(files), coh, sizes))
    print('       胡须后验分布 ≥0.5:%d  0.2-0.5:%d  <0.2:%d ｜ '
          '有色皮肤 ≥0.5:%d  均值 %.2f'
          % (bands[0], bands[1], bands[2], int((col >= 0.5).sum()), float(col.mean())))


print('=== 诊断：模式 3 vs 已知单一角色（对照组）===')
diag(m3, '模式3（疑似老者）')
for p in ['老君', '清凝', '玄离']:
    diag([k for k in who if who[k] == p], p + '（已知单一角色）')
# 顺便：模式 3 里胡须低的那些，被判给了谁
clf_pred = np.load('data/tmp/pred_fused.npy')
low = [x for x in m3 if P[hidx[x], tidx['mustache']] < 0.2]
print('\n模式 3 里胡须后验 <0.2 的 %d 张，四分类判定分布：%s'
      % (len(low), dict(Counter(str(clf_pred[hidx[x]]) for x in low))))
