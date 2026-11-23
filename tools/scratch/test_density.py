# -*- coding: utf-8 -*-
"""实测：这套数据适不适合密度型聚类（HDBSCAN 那一类）。

不用装 hdbscan 也能判断：
  1. 每个点到第 k 近邻的余弦距离分布 —— 有"密度谷"才可能有簇结构
  2. 互 kNN 图的连通分量 —— 若几乎全在一个巨分量里，密度聚类只会吐出 1 个簇
"""
import io
import json
import os

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'

e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
files = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
V = np.array([e[idx[k]] for k in files])
V = V / np.linalg.norm(V, axis=1, keepdims=True)
print('样本 %d，维度 %d' % V.shape)

D = V @ V.T                       # 余弦相似度
np.fill_diagonal(D, -9)
S = D
k = 10
kth = np.sort(S, axis=1)[:, -k:]          # 每个点最大的 k 个相似度
kdist = 1 - kth[:, 0]                     # 到第 k 近邻的"距离"
print('\n=== 到第 %d 近邻的余弦距离分布 ===' % k)
qs = [0, 5, 25, 50, 75, 95, 100]
print('  ' + '  '.join('p%d=%.3f' % (q, np.percentile(kdist, q)) for q in qs))
print('  均值 %.4f 标准差 %.4f（IQR/p50 = %.2f）'
      % (kdist.mean(), kdist.std(),
         (np.percentile(kdist, 75) - np.percentile(kdist, 25)) / np.median(kdist)))

# 互 kNN 图
nb = np.argsort(-S, axis=1)[:, :k]
adj = [[] for _ in range(len(V))]
for i in range(len(V)):
    for j in nb[i]:
        if i in nb[j]:
            adj[i].append(j)
            adj[j].append(i)
seen = [False] * len(V)
comps = []
for s0 in range(len(V)):
    if seen[s0]:
        continue
    stack, comp = [s0], []
    seen[s0] = True
    while stack:
        x = stack.pop()
        comp.append(x)
        for y in adj[x]:
            if not seen[y]:
                seen[y] = True
                stack.append(y)
    comps.append(comp)
comps.sort(key=len, reverse=True)
print('\n=== 互 %dNN 图的连通分量 ===' % k)
print('  分量 %d 个，最大 %d（%.1f%%），前 5 大：%s'
      % (len(comps), len(comps[0]), len(comps[0]) / len(V) * 100,
         [len(c) for c in comps[:5]]))
print('  孤立/小分量（<5 点）共 %d 个，含 %d 点（%.1f%%）'
      % (sum(1 for c in comps if len(c) < 5),
         sum(len(c) for c in comps if len(c) < 5),
         sum(len(c) for c in comps if len(c) < 5) / len(V) * 100))

# 把四个人的锚点标进最大分量，看是否混在一起
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in ['清凝', '老君', '无限', '玄离']:
    for en in final['person'][p]['entries']:
        who[en['file'].replace('\\', '/')] = p
from collections import Counter
big = set(comps[0])
c = Counter(who[files[i]] for i in big if files[i] in who)
print('\n  最大分量里已确认样本的构成：%s' % dict(c))
print('  最大分量的平均内部相似度 %.3f'
      % float(S[np.ix_(list(big)[:800], list(big)[:800])].mean()))
