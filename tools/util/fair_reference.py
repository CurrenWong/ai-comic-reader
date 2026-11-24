# -*- coding: utf-8 -*-
"""公平内聚度参考：用同样张数（24）从四人里抽样算内聚度，
与"配角候选组"的内聚度对比 —— 排除"配角本来角度杂"这个混淆因素。
"""
import io
import json
import os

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

rng = np.random.default_rng(0)
print('=== 公平参考：四人按同样张数抽样的组内相似度中位 ===')
print('  n  = 组张数   |  四人的分布（10 次抽样）')
ref = {}
for n in (10, 24, 53, 79, 120):
    vals = []
    for p in PEOPLE:
        I = [hidx[k] for k in who if who[k] == p]
        if len(I) < n:
            continue
        for _ in range(10):
            sel = rng.choice(I, n, replace=False)
            Z = X[sel]
            S = Z @ Z.T
            iu = np.triu_indices(n, 1)
            vals.append(float(np.median(S[iu])))
    if vals:
        ref[n] = {'med': float(np.median(vals)), 'p25': float(np.percentile(vals, 25)),
                  'min': float(np.min(vals))}
        print('  n=%-4d → 中位 %.3f（p25 %.3f，最低 %.3f）'
              % (n, ref[n]['med'], ref[n]['p25'], ref[n]['min']))

# 各假设组的内聚度重算（同一空间）
hyp = json.load(io.open('data/tmp/char_hypotheses.json', encoding='utf-8'))
print('\n=== 候选组 vs 公平参考（同张数） ===')
print('  候选                张数   组内相似度   同张数参考   判读')
for h in hyp:
    files = [x for x in h['files'] if x in hidx]
    if len(files) < 10:
        continue
    Z = X[[hidx[x] for x in files]]
    S = Z @ Z.T
    iu = np.triu_indices(len(files), 1)
    coh = float(np.median(S[iu]))
    n = min(ref, key=lambda k: abs(k - len(files)))
    r = ref[n]['med']
    verdict = ('★比参考还紧' if coh >= r else
               '△接近参考' if coh >= r - 0.03 else '✗比参考散')
    print('  %-16s %5d   %.3f        %.3f(n=%d)   %s'
          % (h['name'], len(files), coh, r, n, verdict))
json.dump(ref, io.open('data/tmp/fair_ref.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
