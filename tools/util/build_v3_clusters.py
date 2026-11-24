# -*- coding: utf-8 -*-
"""v3 分族：t=0.16 + 融合判定拆分(conf=0.40, share=0.10, 少数簇≥2 张)
 —— 混簇(严)=0、与已确认标签冲突=0、判定一致率 0.956、408 簇。
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
T, CONF, SHARE, MIN_ABS = 0.16, 0.40, 0.10, 2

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
l0 = fcluster(Zl, t=T, criterion='distance')[:N]

lnew = l0.copy()
nxt = int(l0.max()) + 1
for c in sorted(set(l0)):
    idxs = [i for i in range(N) if lnew[i] == c]
    if len(idxs) < 2:
        continue
    hi = [i for i in idxs if confa[i] >= CONF]
    cnt = Counter(pred[i] for i in hi)
    if len(cnt) < 2:
        continue
    keep = {k: v for k, v in cnt.items() if v / len(hi) >= SHARE and v >= MIN_ABS}
    if len(keep) < 2:
        continue
    main = max(keep, key=lambda k: keep[k])
    buckets = defaultdict(list)
    for i in idxs:
        if confa[i] >= CONF and pred[i] in keep and pred[i] != main:
            buckets[pred[i]].append(i)
    for p_, mem in buckets.items():
        for i in mem:
            lnew[i] = nxt
        nxt += 1

cl = defaultdict(list)
for i in range(N):
    cl[lnew[i]].append(i)
order = sorted(cl.items(), key=lambda kv: (-len(kv[1]), kv[0]))

out = {'version': 'v3_t016_eva02split',
       'created': '2026-11-23',
       'method': '层次聚类(cosine, average) t=0.16(相似度0.84) + SigLIP-B⊕EVA02-r224 '
                 '融合判定拆分(置信门0.40, 少数标签占比≥0.10 且≥2张)',
       'note': '新编号空间；与旧 1458 簇、v2(489簇) 均不兼容',
       'n_clusters': len(order),
       'clusters': {}}
for k, (old, mem) in enumerate(order, start=1):
    votes = Counter(pred[i] for i in mem)
    hi = [i for i in mem if confa[i] >= 0.45]
    hv = Counter(pred[i] for i in hi) if hi else votes
    lm = [who.get(heads[i]) for i in mem if who.get(heads[i])]
    out['clusters'][str(k)] = {
        'size': len(mem),
        'files': [heads[i].replace(H4, '') for i in mem],
        'auto_label': votes.most_common(1)[0][0],
        'auto_votes': dict(votes),
        'auto_conf': round(float(np.mean([confa[i] for i in mem])), 3),
        'strict_votes': dict(hv),
        'agree': round(max(hv.values()) / max(1, len(hi)), 3) if hi else 0,
        'confirmed_label': Counter(lm).most_common(1)[0][0] if lm else None,
        'confirmed_n': len(lm),
    }
json.dump(out, io.open('data/clusters/heads_v3_t016_eva02split.json', 'w',
                        encoding='utf-8'), ensure_ascii=False, indent=1)
print('→ data/clusters/heads_v3_t016_eva02split.json（%d 簇）' % len(order))

# 真值迁移
tv = {'version': 'truth_v3', 'created': '2026-11-23', 'clusters': {}}
file2c = {f_: cid for cid, c in out['clusters'].items() for f_ in c['files']}
cl_truth = defaultdict(list)
lost = []
for f_, p in who.items():
    cid = file2c.get(os.path.basename(f_))
    if cid is None:
        lost.append((os.path.basename(f_), p))
    else:
        cl_truth[cid].append((f_, p))
conflicts = []
for cid in out['clusters']:
    mem = cl_truth.get(cid, [])
    cnt = Counter(p for _, p in mem)
    tv['clusters'][cid] = {'label': cnt.most_common(1)[0][0] if cnt else None,
                           'confirmed_n': len(mem), 'votes': dict(cnt),
                           'conflict': len(cnt) > 1,
                           'files': [x for x, _ in mem]}
    if len(cnt) > 1:
        conflicts.append((cid, dict(cnt)))
json.dump(tv, io.open('data/truth_v3.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('  真值迁移 %d 条，未匹配 %d 条，冲突簇 %d 个'
      % (len(who) - len(lost), len(lost), len(conflicts)))

# 统计
sizes = sorted((v['size'] for v in out['clusters'].values()), reverse=True)
unk = [cid for cid, v in tv['clusters'].items() if not v['label']]
mix2 = 0
for cid, v in out['clusters'].items():
    hv = v['strict_votes']
    tot = sum(hv.values())
    strong = [k for k, c in hv.items() if c / tot >= 0.15 and c >= 2]
    if len(strong) > 1:
        mix2 += 1
agree = float(np.mean([v['agree'] for v in out['clusters'].values()]))
print('  簇数 %d / 未知簇 %d / 单张 %d / ≥6张 %d / ≥11张 %d'
      % (len(order), len(unk), sum(1 for s in sizes if s == 1),
         sum(1 for s in sizes if s >= 6), sum(1 for s in sizes if s >= 11)))
print('  混簇(严)=%d  冲突簇=%d  判定一致率=%.3f  混簇(宽)=%d'
      % (mix2, len(conflicts), agree,
         sum(1 for v in out['clusters'].values()
             if len([k for k, c in v['strict_votes'].items()
                     if c / max(1, sum(v['strict_votes'].values())) >= 0.15]) > 1)))
