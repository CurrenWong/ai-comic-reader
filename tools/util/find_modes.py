# -*- coding: utf-8 -*-
"""找"下一个该标注谁"：用「密度峰值 + 贪心去重」代替聚类。

原理：既然没有任何阈值能一刀分开人，那就只要求"铁核心"——
相似度 ≥ 四人的同人 p05（1.235）才算"同一人级别接近"。
在高相似度半径内做密度峰值 + 贪心去重，得到若干"模式"，
按覆盖张数排序 = 出现频次排序 → 就是标注优先级。

诚实声明：一个"模式"不保证是单一角色（正是重叠导致的），
但它是目前最可靠的优先级来源；命名后用监督扩样来提纯。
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

# 池子：不似四人 且 未被确认
pool_files = [x for x in json.load(io.open('data/tmp/new_char_candidates.json',
                                           encoding='utf-8')) if x not in who]
print('未知池子 %d 张' % len(pool_files))
pi = [hidx[x] for x in pool_files]
Y = X[pi]
S = Y @ Y.T
np.fill_diagonal(S, -9)

# 半径 = 四人的同人 p05（1.235）→ "同一人级别接近"
TAU = 1.235
REF_SAME = 1.429      # 四人同人相似度中位
REF_DIFF = 1.234      # 四人异人相似度中位
dens = (S >= TAU).sum(1)
print('密度统计：p50=%d p90=%d max=%d（半径 %.3f）'
      % (np.median(dens), np.percentile(dens, 90), dens.max(), TAU))

covered = np.zeros(len(pi), dtype=bool)
modes = []
order = np.argsort(-dens)
for i in order:
    if covered[i]:
        continue
    nb = np.where(S[i] >= TAU)[0]
    nb = nb[~covered[nb]]
    if len(nb) < 5:
        continue
    covered[nb] = True
    sub = S[np.ix_(nb, nb)]
    iu = np.triu_indices(len(nb), 1)
    coh = float(np.median(sub[iu])) if len(nb) > 1 else 0.0
    modes.append({'center': pool_files[i], 'files': [pool_files[j] for j in nb],
                  'n': len(nb), 'cohesion': coh})
print('得到模式 %d 个，覆盖 %d / %d 张（未覆盖 %d）'
      % (len(modes), covered.sum(), len(pi), (~covered).sum()))
modes.sort(key=lambda m: -m['n'])
print('\n=== 按出现频次排序（这就是标注优先级）===')
print('  序  模式中心         覆盖张数  内聚度  参考:同人 %.3f / 异人 %.3f'
      % (REF_SAME, REF_DIFF))
for k, m in enumerate(modes[:15], 1):
    verdict = ('★内聚像同一人' if m['cohesion'] >= REF_SAME * 0.95 else
               '▲偏低' if m['cohesion'] >= REF_DIFF else '✗散（可能混人）')
    print('  %2d  %-16s %5d    %.3f  %s'
          % (k, m['center'], m['n'], m['cohesion'], verdict))

json.dump(modes, io.open('data/tmp/modes.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/modes.json（%d 个模式）' % len(modes))
