# -*- coding: utf-8 -*-
"""改进扩样：给新角色加「背景负类」（从未知池里取远离种子的图）→ 抑制过冲。"""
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
lab = {p: [hidx[k] for k in who if who[k] == p] for p in PEOPLE}
pool = [hidx[x] for x in json.load(io.open('data/tmp/new_char_candidates.json',
                                           encoding='utf-8')) if x not in who]
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

modes = json.load(io.open('data/tmp/modes.json', encoding='utf-8'))
rng = np.random.default_rng(7)


def run(seed_idx, neg_mode, label):
    rest_pool = [i for i in pool if i not in seed_idx]
    S = X[seed_idx]
    sim = np.max(X[rest_pool] @ S.T, axis=1)
    if neg_mode == 'none':
        others = [i for p in PEOPLE for i in lab[p]]
        tr = seed_idx + others
        ytr = ['NEW'] * len(seed_idx) + [who[os.path.basename(heads[i])] for i in others]
    else:
        lo = np.percentile(sim, 40)
        bg = [rest_pool[k] for k in range(len(rest_pool)) if sim[k] <= lo]
        others = [i for p in PEOPLE for i in lab[p]]
        tr = seed_idx + others + bg
        ytr = (['NEW'] * len(seed_idx)
               + [who[os.path.basename(heads[i])] for i in others]
               + ['背景'] * len(bg))
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000, C=0.05))
    clf.fit(X[tr], ytr)
    pr = clf.predict(X[rest_pool])
    n_new = int((pr == 'NEW').sum())
    # 未在池里的本人图（如果 seed 属于四人之一）能否召回
    rec = None
    if label in PEOPLE:
        hold = [i for i in lab[label] if i not in seed_idx]
        if hold:
            rec = float((clf.predict(X[hold]) == 'NEW').mean())
    return n_new, rec


print('=== 模式 3（老者 73 张）圈 12 张 ===')
m3 = [hidx[x] for x in modes[2]['files'] if x in hidx]
seed = list(rng.choice(m3, 12, replace=False))
for nm in ('none', 'bg'):
    n_new, _ = run(seed, nm, '老者?')
    print('  负类=%s → 未知池扩样 %d 张（该组共 %d 张）' % (nm, n_new, len(m3)))

print('\n=== 顺便复验四人的召回（加背景负类后是否下降）===')
for p in PEOPLE:
    I = lab[p]
    seed = list(rng.choice(I, min(10, len(I)), replace=False))
    hold = [i for i in I if i not in seed]
    others = [i for q in PEOPLE if q != p for i in lab[q]]
    # 加背景：未知池里远离种子的
    S = X[seed]
    sim = np.max(X[pool] @ S.T, axis=1)
    lo = np.percentile(sim, 40)
    bg = [pool[k] for k in range(len(pool)) if sim[k] <= lo]
    for nm, tr, ytr in [
        ('无背景', seed + others,
         ['NEW'] * len(seed) + [who[os.path.basename(heads[i])] for i in others]),
        ('加背景', seed + others + bg,
         ['NEW'] * len(seed) + [who[os.path.basename(heads[i])] for i in others]
         + ['背景'] * len(bg))]:
        clf = make_pipeline(StandardScaler(),
                            LogisticRegression(max_iter=5000, C=0.05))
        clf.fit(X[tr], ytr)
        rec = float((clf.predict(X[hold]) == 'NEW').mean())
        fp = float((clf.predict(X[others]) == 'NEW').mean())
        exp = int((clf.predict(X[pool]) == 'NEW').sum())
        print('  %s %s：召回 %.1f%%  误伤 %.1f%%  扩样 %d 张'
              % (p, nm, rec * 100, fp * 100, exp))
