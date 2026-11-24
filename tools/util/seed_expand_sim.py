# -*- coding: utf-8 -*-
"""验证「圈 10 张 → 监督扩样」到底能找回多少：
把人当未知来模拟 —— 只给该角色 10 张种子，其余全部藏起来。
测：① 对本人其余图的召回 ② 对其他三人的误伤 ③ 会扩出多少张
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
lab = {p: [hidx[k] for k in who if who[k] == p] for p in PEOPLE}
pool = [hidx[x] for x in json.load(io.open('data/tmp/new_char_candidates.json',
                                           encoding='utf-8')) if x not in who]
print('四人样本：%s；未知池 %d 张'
      % ({p: len(v) for p, v in lab.items()}, len(pool)))

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(7)
print('\n模拟：只给该角色 10 张种子，其余三名角色的样本照常给（当作已知）')
print('  目标              召回(本人其余)  误伤(其他三人)  扩样量(未知池)')
summary = {}
for target in ['清凝', '老君', '无限', '玄离']:
    recs, fps, exps = [], [], []
    for trial in range(6):
        I = lab[target]
        seed = list(rng.choice(I, min(10, len(I)), replace=False))
        hold = [i for i in I if i not in seed]
        others = [i for p in PEOPLE if p != target for i in lab[p]]
        tr = seed + others
        ytr = ['NEW'] * len(seed) + [who[os.path.basename(heads[i])] for i in others]
        clf = make_pipeline(StandardScaler(),
                            LogisticRegression(max_iter=5000, C=0.05))
        clf.fit(X[tr], ytr)
        # 召回：其余本人图被判为 NEW
        ph = clf.predict(X[hold])
        recs.append(float((ph == 'NEW').mean()))
        # 误伤：其他三人的图被判为 NEW
        po = clf.predict(X[others])
        fps.append(float((po == 'NEW').mean()))
        # 扩样量
        pp = clf.predict(X[pool])
        exps.append(int((pp == 'NEW').sum()))
    summary[target] = {'recall': float(np.mean(recs)), 'fp': float(np.mean(fps)),
                       'expand': float(np.mean(exps))}
    print('  %-6s（%3d 张）    %5.1f%%          %5.1f%%          %5.0f 张'
          % (target, len(lab[target]), np.mean(recs) * 100, np.mean(fps) * 100,
             np.mean(exps)))
# 10 张种子能覆盖本人多少？给个参照
print('\n解读：召回高 = 圈 10 张就能找回本人大部分图；误伤低 = 不会把别人算进来；'
      '扩样量 = 会在未知池里圈出多少张候选')
json.dump(summary, io.open('data/tmp/seed_expand_sim.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# 顺便：模式 3（老者 73 张）用同样的方法，看圈 12 张能覆盖多少
modes = json.load(io.open('data/tmp/modes.json', encoding='utf-8'))
m3 = [x for x in modes[2]['files'] if x in hidx]      # 模式 3 是第 3 个
if len(m3) >= 20:
    seed = list(rng.choice([hidx[x] for x in m3], 12, replace=False))
    rest = [hidx[x] for x in m3 if hidx[x] not in seed]
    others = [i for p in PEOPLE for i in lab[p]]
    tr = seed + others
    ytr = ['老者?'] * len(seed) + [who[os.path.basename(heads[i])] for i in others]
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000, C=0.05))
    clf.fit(X[tr], ytr)
    cov = float((clf.predict(X[rest]) == '老者?').mean())
    exp = int((clf.predict(X[pool]) == '老者?').sum())
    print('\n模拟「模式 3 老者（%d 张）」：只圈 12 张种子 → 覆盖该组其余 %.0f%%，'
          '在未知池扩出 %d 张' % (len(m3), cov * 100, exp))
