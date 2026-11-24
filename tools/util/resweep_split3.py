# -*- coding: utf-8 -*-
"""v4：少数组只要 ≥N 张就单独拆出来（不再要求占比）→ 簇内不再混人。"""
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
pred = np.load('data/tmp/pred_fused.npy')
confa = np.load('data/tmp/pred_conf.npy')
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = en['file'].replace('\\', '/')
        if k in idx:
            who[k] = p

from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist

anchors = [en['file'].replace('\\', '/') for p in PEOPLE
           for en in final['person'][p]['entries']
           if en['source'] in ('确认图(679ac59种子)', '用户点名(heads_v4)')]
norm = lambda X: X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
Z = norm(np.vstack([Xb, np.array([e[idx[k]] for k in anchors])]))
N = len(heads)
Zl = linkage(pdist(Z, metric='cosine'), method='average')


def split(l0, conf, min_abs):
    lnew = l0.copy()
    nxt = int(l0.max()) + 1
    for c in sorted(set(l0)):
        idxs = [i for i in range(N) if lnew[i] == c]
        if len(idxs) < 2:
            continue
        hi = [i for i in idxs if confa[i] >= conf]
        cnt = Counter(pred[i] for i in hi)
        if len(cnt) < 2:
            continue
        keep = {k for k, v in cnt.items() if v >= min_abs}
        keepcnt = {k: cnt[k] for k in keep}
        if len(keep) < 2:
            continue
        main = max(keep, key=lambda k: keepcnt[k])
        buckets = defaultdict(list)
        for i in idxs:
            if confa[i] >= conf and pred[i] in keep and pred[i] != main:
                buckets[pred[i]].append(i)
        for p_, mem in buckets.items():
            for i in mem:
                lnew[i] = nxt
            nxt += 1
    return lnew


def stats(labels):
    cl = defaultdict(list)
    for i in range(N):
        cl[labels[i]].append(i)
    mix = 0
    agree = []
    for c, mem in cl.items():
        hi = [i for i in mem if confa[i] >= 0.45]
        if not hi:
            continue
        cnt = Counter(pred[i] for i in hi)
        tot = len(hi)
        if len([k for k, v in cnt.items() if v / tot >= 0.15]) > 1:
            mix += 1
        agree.append(max(cnt.values()) / tot)
    conf_lab = defaultdict(set)
    for c, mem in cl.items():
        for i in mem:
            if who.get(heads[i]):
                conf_lab[c].add(who[heads[i]])
    conflict = sum(1 for c, s in conf_lab.items() if len(s) > 1)
    return {'n': len(cl), 'mix': mix, 'conflict': conflict,
            'agree': float(np.mean(agree)),
            'single': sum(1 for c, mem in cl.items() if len(mem) == 1)}


print('   t   conf  min_abs |  簇数  单张  混簇  冲突  一致率')
rows = []
for t in (0.16, 0.17):
    l0 = fcluster(Zl, t=t, criterion='distance')[:N]
    for conf in (0.40, 0.50, 0.60):
        for ma in (2, 3, 4, 6):
            l = split(l0, conf, ma)
            s = stats(l)
            rows.append((t, conf, ma, s))
            print('  %.2f  %.2f   %d     | %5d %5d %5d %5d  %.3f'
                  % (t, conf, ma, s['n'], s['single'], s['mix'], s['conflict'],
                     s['agree']))
best = min(rows, key=lambda r: (r[3]['mix'] * 2 + r[3]['conflict'] * 3
                                + (1 - r[3]['agree']) * 40))
print('\n  推荐：t=%.2f conf=%.2f min_abs=%d → 簇%d 单张%d 混簇%d 冲突%d 一致率%.3f'
      % (best[0], best[1], best[2], best[3]['n'], best[3]['single'], best[3]['mix'],
         best[3]['conflict'], best[3]['agree']))
json.dump({'best': {'t': best[0], 'conf': best[1], 'min_abs': best[2], **best[3]},
           'rows': [[r[0], r[1], r[2], r[3]] for r in rows]},
          io.open('data/tmp/split_sweep3.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
