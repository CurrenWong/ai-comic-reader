# -*- coding: utf-8 -*-
"""EVA02 特征对「分族」本身有没有用：在 159 个已确认样本上做层次聚类，
与 SigLIP-B 用同一套协议对比纯度/召回。附：几种融合组合的分类准确率。"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[en['file'].replace('\\', '/')] = p
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
lab = [k for k in heads if k in who]
y = np.array([who[k] for k in lab])

FT = np.load('data/tmp/feat_eva02_tagger.npy')
LT = np.load('data/tmp/logits_eva02_tagger.npy')
PT = np.log(1 / (1 + np.exp(-LT)) + 1e-6)
e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
XB = np.array([e[idx[k]] for k in lab])
E2 = np.load('data/tmp/emb_sigliplarge384.npy')

from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

loo = LeaveOneOut()
per_count = Counter(y)


def classify(X, name):
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    pred = cross_val_predict(make_pipeline(StandardScaler(),
                                           LogisticRegression(max_iter=5000, C=0.05)),
                              Xn, y, cv=loo)
    per = {p: float((pred[y == p] == p).mean()) for p in PEOPLE}
    # 类中心（加一个标签就能用，工作流更省）
    cen = {p: Xn[y == p].mean(0) for p in PEOPLE}
    cen = {p: v / np.linalg.norm(v) for p, v in cen.items()}
    cp = [max(cen, key=lambda p: float(Xn[i] @ cen[p])) for i in range(len(y))]
    print('  %-28s 逻辑回归 %5.1f%%  类中心 %5.1f%%   '
          % (name, (pred == y).mean() * 100, (np.array(cp) == y).mean() * 100)
          + ' '.join('%s %.0f%%' % (p, per[p] * 100) for p in PEOPLE))
    return (pred == y).mean()


def cluster_quality(X, name):
    """在已确认样本上做层次聚类，看同人是否聚到一起（纯度/召回）。"""
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    Zl = linkage(pdist(Xn, metric='cosine'), method='average')
    out = []
    for t in (0.06, 0.08, 0.10, 0.12, 0.14):
        lb = fcluster(Zl, t=t, criterion='distance')
        cl = defaultdict(list)
        for i, c in enumerate(lb):
            cl[c].append(i)
        Ps, Rs = [], []
        for i in range(len(y)):
            mem = cl[lb[i]]
            same = sum(1 for q in mem if y[q] == y[i])
            Ps.append(same / len(mem))
            Rs.append(same / per_count[y[i]])
        P, R = float(np.mean(Ps)), float(np.mean(Rs))
        F = 0 if P + R == 0 else 2 * P * R / (P + R)
        mixed = sum(1 for c in cl if len({y[q] for q in cl[c]}) > 1)
        out.append((t, len(cl), P, R, F, mixed))
    best = max(out, key=lambda r: r[4])
    print('  %-22s ' % name + '  '.join(
        't=%.2f(簇%d P%.2f R%.2f F%.2f 混%d)' % (t, n, P, R, F, m)
        for t, n, P, R, F, m in out))
    print('  %-22s → 最优 t=%.2f  F1=%.3f  跨人簇 %d' % ('', best[0], best[4], best[5]))
    return best


print('=== 分类准确率（159 样本留一） ===')
classify(XB, 'SigLIP-B（基线）')
classify(FT, 'EVA02 特征')
classify(PT, 'EVA02 标签后验')
classify(np.hstack([XB, PT]), 'SigLIP-B + 标签后验')
classify(np.hstack([XB, FT]), 'SigLIP-B + EVA02 特征')
classify(np.hstack([XB, FT, PT]), 'SigLIP-B + EVA02 + 标签后验')

print('\n=== 聚类质量（159 样本内层次聚类） ===')
cluster_quality(XB, 'SigLIP-B（基线）')
cluster_quality(FT, 'EVA02 特征')
cluster_quality(PT, 'EVA02 标签后验')
cluster_quality(np.hstack([XB, FT]), 'SigLIP-B + EVA02 特征')
cluster_quality(np.hstack([XB, FT, PT]), 'SigLIP-B + EVA02 + 后验')
