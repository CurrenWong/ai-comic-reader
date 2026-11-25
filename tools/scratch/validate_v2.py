# -*- coding: utf-8 -*-
"""v2 分族方案验证：逐簇留一 + 拆分置信门/阈值扫描，选最优配置。"""
import csv
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']

e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
Xb = np.array([e[idx[k]] for k in heads])
Xe = np.load('data/tmp/emb_eva02_r224.npy')
ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
eidx = {k: i for i, k in enumerate(ef)}
Xe = np.array([Xe[eidx[k]] for k in heads])

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = en['file'].replace('\\', '/')
        if k in idx:
            who[k] = p
lab_idx = [i for i, k in enumerate(heads) if k in who]
y = np.array([who[heads[i]] for i in lab_idx])
per_count = Counter(y)

# 旧簇号 → 文件
old = defaultdict(list)
rows = list(csv.reader(io.open('data/clusters/head_siglip_assign.csv',
                                encoding='utf-8')))
hdr = rows[0]
print('旧表头:', hdr)
ci = 1 if len(hdr) > 1 and not hdr[1].replace('.', '').isdigit() else 0
for r in rows[1:]:
    if len(r) > ci:
        old[r[ci]].append(r[0])
print('旧簇数 %d' % len(old))
for cid in ['1294', '1346', '1108', '1153']:
    print('  簇 %s -> %d 张  例 %s' % (cid, len(old.get(cid, [])), old.get(cid, [])[:2]))

from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def norm(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)


def mk(Xtr, ytr):
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000, C=0.05))
    clf.fit(Xtr, ytr)
    return clf


Xfu = np.hstack([norm(Xb), norm(Xe)])
Xbb = norm(Xb)

# ---------- 逐簇留一 ----------
print('\n=== 逐簇留一验证（把被测簇整个剔出训练集） ===')
for cid, expect in [('1294', '清凝'), ('1346', '老君'), ('1108', '老君'),
                    ('1153', '玄离')]:
    mem = [i for i, k in enumerate(heads)
           if k.replace(H4, '') in old.get(cid, [])]
    if not mem:
        print('  簇 %s：文件没匹配上' % cid)
        continue
    tr = [i for i in lab_idx if i not in mem]
    ytr = np.array([who[heads[i]] for i in tr])
    line = '  簇 %s（%d 张，期望 %s）：' % (cid, len(mem), expect)
    for tag, X in [('SigLIP-B', Xbb), ('融合', Xfu)]:
        clf = mk(X[tr], ytr)
        pr = clf.predict(X[mem])
        cnt = Counter(pr)
        top = cnt.most_common(1)[0]
        line += '  %s→%s(%d票/%d张) %s' % (
            tag, top[0], top[1], len(mem), '✓' if top[0] == expect else '✗')
    print(line)

# ---------- 参数扫描 ----------
anchors = [en['file'].replace('\\', '/') for p in PEOPLE
           for en in final['person'][p]['entries']
           if en['source'] in ('确认图(679ac59种子)', '用户点名(heads_v4)')]
Z = norm(np.vstack([Xb, np.array([e[idx[k]] for k in anchors])]))
N = len(heads)
Zl = linkage(pdist(Z, metric='cosine'), method='average')
clf_fu = mk(Xfu[lab_idx], y)
proba_fu = clf_fu.predict_proba(Xfu)
CLS = clf_fu.classes_


def split(labels, min_share, conf):
    new = labels.copy()
    nxt = int(labels.max()) + 1
    for c in sorted(set(labels)):
        idxs = [i for i in range(N) if labels[i] == c]
        if len(idxs) < 2:
            continue
        pred = [(CLS[int(np.argmax(proba_fu[i]))], float(np.max(proba_fu[i])))
                for i in idxs]
        cp = [p for p, q in pred if q >= conf]
        cnt = Counter(cp)
        if len(cnt) < 2:
            continue
        keep = {k for k, v in cnt.items() if v / len(cp) >= min_share}
        if len(keep) < 2:
            continue
        main = max(keep, key=lambda k: cnt[k])
        buckets = defaultdict(list)
        for i, (p, q) in zip(idxs, pred):
            if q >= conf and p in keep and p != main:
                buckets[p].append(i)
        for p, mem in buckets.items():
            for i in mem:
                new[i] = nxt
            nxt += 1
    return new


def bcubed(labels):
    cl = defaultdict(list)
    for pos, gi in enumerate(lab_idx):
        cl[labels[gi]].append(pos)
    Ps, Rs = [], []
    for pos in range(len(lab_idx)):
        mem = cl[labels[lab_idx[pos]]]
        same = sum(1 for q in mem if who[heads[lab_idx[q]]] == who[heads[lab_idx[pos]]])
        Ps.append(same / len(mem))
        Rs.append(same / per_count[who[heads[lab_idx[pos]]]])
    P, R = float(np.mean(Ps)), float(np.mean(Rs))
    return P, R, (0 if P + R == 0 else 2 * P * R / (P + R))


def prof(labels):
    cl = defaultdict(list)
    for i in range(N):
        cl[labels[i]].append(i)
    sizes = sorted((len(v) for v in cl.values()), reverse=True)
    labc = {c for c in cl if any(labels[i] == c for i in lab_idx)}
    mixed = sum(1 for c in cl if len({who[heads[lab_idx[q]]] for q, gi in
                                      enumerate(lab_idx) if labels[gi] == c}) > 1)
    return len(cl), len(cl) - len(labc), sum(1 for s in sizes if s == 1), mixed


print('\n=== 参数扫描（融合判定） ===')
print('   t     conf  share |  簇数  未知簇 单张簇 混簇 |  P      R      F1')
best = None
for t in (0.12, 0.13, 0.14, 0.15, 0.16):
    l0 = fcluster(Zl, t=t, criterion='distance')[:N]
    for conf in (0.6, 0.7, 0.8):
        for share in (0.2, 0.3):
            l = split(l0, share, conf)
            P, R, F = bcubed(l)
            n, unk, sg, mx = prof(l)
            print('  %.2f   %.1f   %.1f  | %5d  %5d  %5d  %3d | %.3f  %.3f  %.3f'
                  % (t, conf, share, n, unk, sg, mx, P, R, F))
            if mx <= 1 and (best is None or (F, -n) > (best[0], -best[1])):
                best = (F, n, t, conf, share, P, R)
print('\n  混簇 ≤1 的最优：F1=%.3f 簇数=%d  t=%.2f conf=%.1f share=%.1f P=%.3f R=%.3f'
      % best)
