# -*- coding: utf-8 -*-
"""找扩样的操作点：背景负类规模 × 类权重平衡。指标：召回 / 误伤 / 扩样量。"""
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
rng = np.random.default_rng(11)
modes = json.load(io.open('data/tmp/modes.json', encoding='utf-8'))

print('%-28s %8s %8s %8s' % ('配置', '召回(四人均)', '误伤', '老者扩样'))
print('%-28s %8s %8s %8s' % ('', '', '', '(组内 73 张)'))
for bg_n in (0, 60, 120):
    for bal in (False, True):
        recs, fps = [], []
        for p in PEOPLE:
            I = lab[p]
            seed = list(rng.choice(I, min(10, len(I)), replace=False))
            hold = [i for i in I if i not in seed]
            others = [i for q in PEOPLE if q != p for i in lab[q]]
            tr = seed + others
            ytr = ['NEW'] * len(seed) + [who[os.path.basename(heads[i])] for i in others]
            if bg_n:
                S = X[seed]
                sim = np.max(X[pool] @ S.T, axis=1)
                cand = np.argsort(sim)[:bg_n]
                bg = [pool[k] for k in cand]
                tr += bg
                ytr += ['背景'] * len(bg)
            clf = make_pipeline(StandardScaler(),
                                LogisticRegression(max_iter=5000, C=0.05,
                                                   class_weight='balanced' if bal else None))
            clf.fit(X[tr], ytr)
            recs.append(float((clf.predict(X[hold]) == 'NEW').mean()))
            fps.append(float((clf.predict(X[others]) == 'NEW').mean()))
        # 老者的扩样量
        m3 = [hidx[x] for x in modes[2]['files'] if x in hidx]
        sd = list(rng.choice(m3, 12, replace=False))
        others = [i for p in PEOPLE for i in lab[p]]
        tr = sd + others
        ytr = ['老者?'] * len(sd) + [who[os.path.basename(heads[i])] for i in others]
        if bg_n:
            S = X[sd]
            sim = np.max(X[pool] @ S.T, axis=1)
            bg = [pool[k] for k in np.argsort(sim)[:bg_n]]
            tr += bg
            ytr += ['背景'] * len(bg)
        clf = make_pipeline(StandardScaler(),
                            LogisticRegression(max_iter=5000, C=0.05,
                                               class_weight='balanced' if bal else None))
        clf.fit(X[tr], ytr)
        exp = int((clf.predict(X[pool]) == '老者?').sum())
        print('%-28s %7.1f%% %7.1f%% %8d'
              % ('背景 %d 张, 平衡=%s' % (bg_n, bal), np.mean(recs) * 100,
                 np.mean(fps) * 100, exp))
