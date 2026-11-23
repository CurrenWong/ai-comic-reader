# -*- coding: utf-8 -*-
"""HDBSCAN vs 层次聚类：用 163 个已确认样本算 BCubed P/R/F1 做公平对比。

BCubed（对每个已确认样本 i）：
  P_i = 同簇中与 i 同人的已确认样本数 / 同簇已确认样本数
  R_i = 同簇中与 i 同人的已确认样本数 / 全库与 i 同人的已确认样本数
噪声点（HDBSCAN 的 -1）按"自成一簇"处理。
产物：chars/头图聚类/聚类方法对比.md、data/clusters/cluster_method_cmp.json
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
files = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
V = np.array([e[idx[k]] for k in files])
V = V / np.linalg.norm(V, axis=1, keepdims=True)

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = en['file'].replace('\\', '/')
        if k in idx:
            who[k] = p
lab_idx = [i for i, k in enumerate(files) if k in who]
print('已确认样本 %d 个（用于评分）' % len(lab_idx))
person = [who[files[i]] for i in lab_idx]
per_count = Counter(person)
print('  %s' % dict(per_count))


def bcubed(labels):
    """labels: 与 files 等长的簇号数组（可为 -1=噪声）。"""
    cl = defaultdict(list)          # 簇号 → 已确认样本在 lab_idx 中的位置
    for pos, gi in enumerate(lab_idx):
        c = labels[gi]
        cl[('noise', pos) if c == -1 else c].append(pos)
    Ps, Rs = [], []
    for pos in range(len(lab_idx)):
        c = labels[lab_idx[pos]]
        members = cl[('noise', pos)] if c == -1 else cl[c]
        same = sum(1 for q in members if person[q] == person[pos])
        Ps.append(same / len(members))
        Rs.append(same / per_count[person[pos]])
    P, R = float(np.mean(Ps)), float(np.mean(Rs))
    F = 0 if P + R == 0 else 2 * P * R / (P + R)
    return P, R, F


rows = []
# ---------- A. 层次聚类 ----------
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist

Z = np.vstack([V, np.array([V[idx[k]] for k in
                            [en['file'].replace('\\', '/') for p in PEOPLE
                             for en in final['person'][p]['entries']
                             if en['source'] in ('确认图(679ac59种子)',
                                                 '用户点名(heads_v4)')]])])
Zl = linkage(pdist(Z, metric='cosine'), method='average')
for t in [0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.20]:
    lab = fcluster(Zl, t=t, criterion='distance')
    n_cl = len(set(lab))
    P, R, F = bcubed(lab)
    # 四个人是否被并进同一簇
    mix = sum(1 for c in set(lab) if len({person[pos] for pos, gi in
                                          enumerate(lab_idx) if lab[gi] == c}) > 1)
    rows.append(('层次聚类 t=%.2f(相似度%.2f)' % (t, 1 - t), n_cl, P, R, F, mix))
    print('层次 t=%.2f 簇%5d  P=%.3f R=%.3f F1=%.3f  跨人簇 %d'
          % (t, n_cl, P, R, F, mix))

# ---------- B. HDBSCAN（sklearn 的 BallTree 不支持 cosine，改用预计算余弦距离）----------
import hdbscan

Dm = np.clip(1.0 - (V @ V.T), 0, 2).astype('float64')
np.fill_diagonal(Dm, 0.0)
print('\n预计算余弦距离矩阵 %s（供 HDBSCAN metric=precomputed 用）' % (Dm.shape,))

for mcs in [3, 5, 10, 20, 40]:
    for ms in [1, 3, 5]:
        cl = hdbscan.HDBSCAN(min_cluster_size=mcs, min_samples=ms,
                             metric='precomputed', core_dist_n_jobs=-1)
        lab = cl.fit_predict(Dm)
        n_cl = len(set(lab) - {-1})
        noise = int((lab == -1).sum())
        P, R, F = bcubed(lab)
        lab_noise = sum(1 for gi in lab_idx if lab[gi] == -1)
        mix = sum(1 for c in set(lab) if c != -1 and len(
            {person[pos] for pos, gi in enumerate(lab_idx) if lab[gi] == c}) > 1)
        rows.append(('HDBSCAN mcs=%d ms=%d' % (mcs, ms), n_cl, P, R, F, mix))
        print('HDBSCAN mcs=%-2d ms=%d  簇%5d 噪声%5d(%.0f%%，其中已确认 %d)  '
              'P=%.3f R=%.3f F1=%.3f  跨人簇 %d'
              % (mcs, ms, n_cl, noise, noise / len(V) * 100, lab_noise,
                 P, R, F, mix))

rows.sort(key=lambda r: -r[4])
print('\n=== 按 F1 排序前 8 ===')
for nm, n_cl, P, R, F, mix in rows[:8]:
    print('  %-28s 簇%5d P=%.3f R=%.3f F1=%.3f 跨人簇 %d' % (nm, n_cl, P, R, F, mix))

json.dump([{'method': r[0], 'n_clusters': r[1], 'P': r[2], 'R': r[3],
            'F1': r[4], 'mixed_clusters': r[5]} for r in rows],
          io.open('data/clusters/cluster_method_cmp.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

L = ['# 聚类方法对比：HDBSCAN vs 层次聚类\n',
     '评分：**BCubed**（对每个已确认样本算同簇同人率）—— P=精确率（同簇里是不是都同人）、'
     'R=召回率（同人的是不是都在同簇）、F1。样本 = 真值表里 %d 个已确认头图。\n'
     % len(lab_idx),
     '\n注意 HDBSCAN 的噪声点（-1）按"自成一簇"处理，这会让它的精确率虚高、召回率虚低。\n',
     '\n| 方法 | 簇数 | P | R | F1 | 跨人簇 |', '|---|---|---|---|---|---|']
for nm, n_cl, P, R, F, mix in rows:
    L.append('| %s | %d | %.3f | %.3f | **%.3f** | %d |' % (nm, n_cl, P, R, F, mix))
io.open('chars/头图聚类/聚类方法对比.md', 'w', encoding='utf-8').write('\n'.join(L))
print('\n-> chars/头图聚类/聚类方法对比.md')
