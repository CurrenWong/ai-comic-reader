# -*- coding: utf-8 -*-
"""重新定义「混簇」并重扫拆分参数。

问题：旧的「跨人簇」指标只统计含已确认人的簇 → 漏掉未知角色之间的混
（例：簇 8 = 70 张，自动判定 玄离31/无限23/清凝12/老君4，明显 4 个人）。

新指标：
- 疑似混簇：簇内出现 ≥2 种预测标签，且每种占比 ≥ share、该标签成员置信 ≥ conf
- 判定一致率：簇内多数标签占比（越高说明簇越"纯"）
扫描 (t, conf, share)，目标：纯度高 + 混簇少 + 簇数少。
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
eidx = {k: i for i, k in enumerate(ef)}
Xe = np.array([Xe[eidx[k]] for k in heads])

pred = np.load('data/tmp/pred_fused.npy')
confa = np.load('data/tmp/pred_conf.npy')
print('逐张判定 %d，置信 中位 %.2f' % (len(pred), float(np.median(confa))))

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

anchors = [en['file'].replace('\\', '/') for p in PEOPLE
           for en in final['person'][p]['entries']
           if en['source'] in ('确认图(679ac59种子)', '用户点名(heads_v4)')]
norm = lambda X: X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
Z = norm(np.vstack([Xb, np.array([e[idx[k]] for k in anchors])]))
N = len(heads)
Zl = linkage(pdist(Z, metric='cosine'), method='average')


def split(labels, conf, share, min_abs=2):
    """按预测标签拆分：参与拆分的成员置信 ≥ conf，且该标签在簇内占比 ≥ share，
    且该标签成员数 ≥ min_abs（太少的当作噪声，不单独成簇）。"""
    new = labels.copy()
    nxt = int(labels.max()) + 1
    for c in sorted(set(labels)):
        idxs = [i for i in range(N) if labels[i] == c]
        if len(idxs) < 2:
            continue
        hi = [i for i in idxs if confa[i] >= conf]
        cnt = Counter(pred[i] for i in hi)
        if len(cnt) < 2:
            continue
        keep = {k for k, v in cnt.items() if v / len(hi) >= share and v >= min_abs}
        if len(keep) < 2:
            continue
        main = max(keep, key=lambda k: cnt[k])
        buckets = defaultdict(list)
        for i in idxs:
            if confa[i] >= conf and pred[i] in keep and pred[i] != main:
                buckets[pred[i]].append(i)
        for p_, mem in buckets.items():
            for i in mem:
                new[i] = nxt
            nxt += 1
    return new


def stats(labels):
    cl = defaultdict(list)
    for i in range(N):
        cl[labels[i]].append(i)
    # BCubed（只用已确认样本）
    Ps, Rs = [], []
    for pos, gi in enumerate(lab_idx):
        mem = cl[labels[gi]]
        same = sum(1 for q in mem
                   if who.get(heads[q]) == who.get(heads[lab_idx[pos]]))
        Ps.append(same / len(mem))
        Rs.append(same / per_count[who[heads[lab_idx[pos]]]])
    P, R = float(np.mean(Ps)), float(np.mean(Rs))
    F = 0 if P + R == 0 else 2 * P * R / (P + R)
    # 疑似混簇（用预测标签）：≥2 种标签，各占 ≥15% 且各有 ≥2 个成员
    mix = 0
    mix2 = 0
    pure_hi = []
    conflict = 0
    for c, mem in cl.items():
        hi = [i for i in mem if confa[i] >= 0.45]
        if not hi:
            continue
        cnt = Counter(pred[i] for i in hi)
        tot = len(hi)
        parts = [v for v in cnt.values() if v / tot >= 0.15]
        if len(parts) > 1:
            mix += 1
        strong = [k for k, v in cnt.items() if v / tot >= 0.15 and v >= 2]
        if len(strong) > 1:
            mix2 += 1
        pure_hi.append(max(cnt.values()) / tot)
        # 与已确认标签冲突
        conf_lab = {who.get(heads[i]) for i in mem if who.get(heads[i])}
        if len(conf_lab) > 1:
            conflict += 1
    return {'n': len(cl), 'P': P, 'R': R, 'F1': F, 'mix': mix, 'mix2': mix2,
            'conflict': conflict,
            'agree': float(np.mean(pure_hi)),
            'unknown': len(cl) - len({c for c in cl if any(labels[i] == c for i in lab_idx)})}


print('\n   t    conf share |  簇数  R      F1   混簇宽 混簇严 冲突  一致率')
rows = []
for t in (0.14, 0.15, 0.16, 0.17):
    l0 = fcluster(Zl, t=t, criterion='distance')[:N]
    for conf in (0.40, 0.50, 0.60, 0.70):
        for share in (0.10, 0.15, 0.20):
            l = split(l0, conf, share)
            s = stats(l)
            rows.append((t, conf, share, s))
            print('  %.2f  %.2f  %.2f  | %5d  %.3f  %.3f  %4d %4d %4d  %.3f'
                  % (t, conf, share, s['n'], s['R'], s['F1'], s['mix'], s['mix2'],
                     s['conflict'], s['agree']))
# 目标：混簇少 + 一致率高 + 簇数适中
best = min(rows, key=lambda r: (r[3]['mix2'] * 2 + (1 - r[3]['agree']) * 30
                                + r[3]['conflict'] * 3))
print('\n  推荐：t=%.2f conf=%.2f share=%.2f → 簇%d R=%.3f F1=%.3f 混簇宽%d 严%d '
      '冲突%d 一致率%.3f'
      % (best[0], best[1], best[2], best[3]['n'], best[3]['R'],
         best[3]['F1'], best[3]['mix'], best[3]['mix2'], best[3]['conflict'],
         best[3]['agree']))
json.dump({'rows': [[r[0], r[1], r[2], r[3]] for r in rows],
           'best': {'t': best[0], 'conf': best[1], 'share': best[2], **best[3]}},
          io.open('data/tmp/split_sweep2.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
