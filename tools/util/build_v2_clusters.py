# -*- coding: utf-8 -*-
"""用融合分类器（SigLIP-B + EVA02-r224）重跑分族方案，出新版聚类（并行编号）。

要点：
- 聚类仍在 SigLIP-B 的余弦空间做（EVA02 的余弦空间不能聚类，已实测）
- EVA02 只用于「归属判定」（有监督），它把无限从 71% 提到 86%
- 新方案 = 层次聚类 t=0.14 + 融合分类器拆分（置信门 0.6）
- 产物：data/clusters/heads_v2_t014_split.json（新编号，不动旧编号）
"""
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
assert len(ef) == len(heads), (len(ef), len(heads))
eidx = {k: i for i, k in enumerate(ef)}
Xe = np.array([Xe[eidx[k]] for k in heads])
print('特征就绪 %s + %s' % (Xb.shape, Xe.shape))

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

from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

loo = LeaveOneOut()


def norm(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)


def evaluate(X, name):
    Xn = norm(X)[lab_idx]
    pred = cross_val_predict(make_pipeline(StandardScaler(),
                                           LogisticRegression(max_iter=5000, C=0.05)),
                              Xn, y, cv=loo)
    per = {p: float((pred[y == p] == p).mean()) for p in PEOPLE}
    print('  %-26s 逻辑回归 %5.1f%%  ' % (name, (pred == y).mean() * 100)
          + ' '.join('%s %.0f%%' % (p, per[p] * 100) for p in PEOPLE))
    return (pred == y).mean()


print('\n=== 分类器对比（全库特征上，159 样本留一） ===')
evaluate(Xb, 'SigLIP-B（基线）')
evaluate(Xe, 'EVA02-r224')
evaluate(np.hstack([Xb, Xe]), 'SigLIP-B + EVA02 融合')

# ---- 逐簇留一验证（对应真实任务：把被测簇整个剔出训练集） ----
Xfu = np.hstack([norm(Xb), norm(Xe)])
VALID = [('1294', '清凝'), ('1346', '老君'), ('1108', '老君'), ('1153', '玄离')]
print('\n=== 逐簇留一（融合分类器） ===')
ok = 0
for cid, expect in VALID:
    members = [i for i in lab_idx
               if any(cid in heads[i] for _ in [0])]
    # 该簇的全部 head 文件在 heads_v4 里：用簇号在 cluster_assign 里找
    members = [i for i in lab_idx if heads[i].split('_')[0] == cid]
    if not members:
        print('  簇 %s 未找到' % cid)
        continue
    tr = [i for i in lab_idx if i not in members]
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000, C=0.05))
    clf.fit(Xfu[tr], y[[lab_idx.index(i) for i in tr]])
    pr = clf.predict(Xfu[members])
    cnt = Counter(pr)
    top = cnt.most_common(1)[0]
    hit = (top[0] == expect)
    ok += hit
    print('  簇 %s：期望 %s  预测 %s  （%d 张，占比 %.0f%%）  %s'
          % (cid, expect, dict(cnt), len(members),
             100 * top[1] / len(members), 'OK' if hit else '✗'))
print('  → 逐簇留一 %d/%d' % (ok, len(VALID)))

# ---- 分族：现状 vs 新方案 ----
anchors = [en['file'].replace('\\', '/') for p in PEOPLE
           for en in final['person'][p]['entries']
           if en['source'] in ('确认图(679ac59种子)', '用户点名(heads_v4)')]
allf = heads + anchors
Z = np.vstack([norm(Xb), np.array([e[idx[k]] for k in anchors])])
Z = norm(Z)
N = len(heads)
Zl = linkage(pdist(Z, metric='cosine'), method='average')

clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000, C=0.05))
clf.fit(Xfu[lab_idx], y)
proba = clf.predict_proba(Xfu)
CLS = clf.classes_


def split(labels, min_share=0.2, conf=0.6):
    new = labels.copy()
    nxt = int(labels.max()) + 1
    for c in sorted(set(labels)):
        idxs = [i for i in range(N) if labels[i] == c]
        if len(idxs) < 2:
            continue
        pred = [(CLS[int(np.argmax(proba[i]))], float(np.max(proba[i])))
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


def profile(labels):
    cl = defaultdict(list)
    for i in range(N):
        cl[labels[i]].append(i)
    sizes = sorted((len(v) for v in cl.values()), reverse=True)
    labeled_c = {c for c in cl if any(labels[i] == c for i in lab_idx)}
    mixed = sum(1 for c in cl
                if len({who[heads[lab_idx[q]]] for q, gi in enumerate(lab_idx)
                        if labels[gi] == c}) > 1)
    return {'n': len(cl), 'single': sum(1 for s in sizes if s == 1),
            'ge6': sum(1 for s in sizes if s >= 6),
            'ge11': sum(1 for s in sizes if s >= 11),
            'unknown': len(cl) - len(labeled_c), 'mixed': mixed}


print('\n=== 分族方案对比 ===')
rows = []
for tag, t, do_split in [('现状 t=0.10（SigLIP-B 聚类 + SigLIP-B 判定）', 0.10, False),
                         ('t=0.14 + 融合判定拆分', 0.14, True),
                         ('t=0.16 + 融合判定拆分', 0.16, True)]:
    l0 = fcluster(Zl, t=t, criterion='distance')[:N]
    l = split(l0) if do_split else l0
    P, R, F = bcubed(l)
    pf = profile(l)
    rows.append((tag, pf, P, R, F))
    print('  %-38s 簇%5d 未知%5d 单张%4d ≥6张%3d  P=%.3f R=%.3f F1=%.3f 混%d'
          % (tag, pf['n'], pf['unknown'], pf['single'], pf['ge6'], P, R, F,
             pf['mixed']))

# ---- 导出新版聚类（并行编号） ----
l0 = fcluster(Zl, t=0.14, criterion='distance')[:N]
lnew = split(l0)
cl = defaultdict(list)
for i in range(N):
    cl[lnew[i]].append(i)
# 重编号成 1..K，并按簇大小降序
order = sorted(cl.items(), key=lambda kv: (-len(kv[1]), kv[0]))
remap = {old: k + 1 for k, (old, mem) in enumerate(order)}
out = {'version': 'v2_t014_eva02split',
       'created': '2026-11-23',
       'note': '层次聚类 t=0.14(相似度0.86) + EVA02/SigLIP-B 融合分类器拆分(置信门0.6)；'
               '新编号空间，与旧 heads_siglip_assign.csv 不兼容',
       'n_clusters': len(order),
       'clusters': {}}
for old, mem in order:
    k = remap[old]
    pc = Counter(CLS[int(np.argmax(proba[i]))] for i in mem)
    conf = float(np.mean([np.max(proba[i]) for i in mem]))
    lab_members = [who.get(heads[i]) for i in mem]
    lab_members = [x for x in lab_members if x]
    out['clusters'][str(k)] = {
        'size': len(mem),
        'files': [heads[i].replace(H4, '') for i in mem],
        'auto_label': pc.most_common(1)[0][0],
        'auto_votes': dict(pc),
        'auto_conf': round(conf, 3),
        'confirmed_label': Counter(lab_members).most_common(1)[0][0] if lab_members else None,
        'confirmed_n': len(lab_members),
    }
json.dump(out, io.open('data/clusters/heads_v2_t014_eva02split.json', 'w',
                        encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n→ data/clusters/heads_v2_t014_eva02split.json（%d 簇）' % len(order))

# 已知四人在新版里的覆盖
cov = Counter()
for k, v in out['clusters'].items():
    if v['confirmed_label']:
        cov[v['confirmed_label']] += v['confirmed_n']
print('  已确认覆盖:', dict(cov))
