# -*- coding: utf-8 -*-
"""v2 分族定稿：t=0.15 + 融合判定拆分(conf=0.7, share=0.2)
- 逐簇留一验证（用旧簇号）
- 导出新版聚类 JSON（并行编号空间）
- 生成报告 md
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
T, CONF, SHARE = 0.15, 0.7, 0.2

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

# 旧簇 id → 文件（unknown_clusters.json 里有 cluster id 与 files）
oldmap = {}
for c in json.load(io.open('data/clusters/unknown_clusters.json', encoding='utf-8')):
    oldmap[str(c['cluster'])] = [f.replace(H4, '') for f in c['files']]
print('旧簇(验证用) %d 个，例: 簇 1294 -> %d 张 %s'
      % (len(oldmap), len(oldmap.get('1294', [])), oldmap.get('1294', [])[:2]))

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

# ---------- 逐簇留一验证 ----------
print('\n=== 逐簇留一验证（被测簇整个剔出训练集） ===')
VAL = [('1294', '清凝'), ('1346', '老君'), ('1108', '老君'), ('1153', '玄离')]
valid_rows = []
for cid, expect in VAL:
    files = oldmap.get(cid, [])
    mem = [i for i, k in enumerate(heads) if k.replace(H4, '') in files]
    if not mem:
        print('  簇 %s 没匹配到文件' % cid)
        continue
    tr = [i for i in lab_idx if i not in mem]
    ytr = np.array([who[heads[i]] for i in tr])
    clf = mk(Xfu[tr], ytr)
    pr = clf.predict(Xfu[mem])
    cnt = Counter(pr)
    top = cnt.most_common(1)[0]
    share = top[1] / len(mem)
    print('  簇 %s（%d 张）期望 %s → 融合判定 %s：%d 票（%.0f%%） %s'
          % (cid, len(mem), expect, top[0], top[1], share * 100,
             '✓' if top[0] == expect else '✗'))
    valid_rows.append((cid, len(mem), expect, top[0], top[1], share))

# ---------- 建新版聚类 ----------
anchors = [en['file'].replace('\\', '/') for p in PEOPLE
           for en in final['person'][p]['entries']
           if en['source'] in ('确认图(679ac59种子)', '用户点名(heads_v4)')]
Z = norm(np.vstack([Xb, np.array([e[idx[k]] for k in anchors])]))
N = len(heads)
Zl = linkage(pdist(Z, metric='cosine'), method='average')
clf = mk(Xfu[lab_idx], y)
proba = clf.predict_proba(Xfu)
CLS = clf.classes_
l0 = fcluster(Zl, t=T, criterion='distance')[:N]


def split(labels, min_share=SHARE, conf=CONF):
    new = labels.copy()
    nxt = int(labels.max()) + 1
    for c in sorted(set(labels)):
        idxs = [i for i in range(N) if labels[i] == c]
        if len(idxs) < 2:
            continue
        pred = [(CLS[int(np.argmax(proba[i]))], float(np.max(proba[i]))) for i in idxs]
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


lnew = split(l0)
cl = defaultdict(list)
for i in range(N):
    cl[lnew[i]].append(i)
order = sorted(cl.items(), key=lambda kv: (-len(kv[1]), kv[0]))
out = {'version': 'v2_t015_eva02split',
       'created': '2026-11-23',
       'method': '层次聚类(cosine, average) t=0.15(相似度0.85) + '
                 'SigLIP-B⊕EVA02-r224 融合逻辑回归拆分(置信门0.7, 少数占比0.2)',
       'note': '新编号空间；与旧 head_siglip_assign.csv(1458簇) 不兼容，'
               '旧编号仍保留用于已发出的核对批次',
       'n_clusters': len(order),
       'clusters': {}}
for k, (old, mem) in enumerate(order, start=1):
    pc = Counter(CLS[int(np.argmax(proba[i]))] for i in mem)
    conf = float(np.mean([np.max(proba[i]) for i in mem]))
    lm = [who[heads[i]] for i in mem if heads[i] in who]
    out['clusters'][str(k)] = {
        'size': len(mem),
        'files': [heads[i].replace(H4, '') for i in mem],
        'auto_label': pc.most_common(1)[0][0],
        'auto_votes': dict(pc),
        'auto_conf': round(conf, 3),
        'confirmed_label': Counter(lm).most_common(1)[0][0] if lm else None,
        'confirmed_n': len(lm),
    }
json.dump(out, io.open('data/clusters/heads_v2_t015_eva02split.json', 'w',
                        encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n→ data/clusters/heads_v2_t015_eva02split.json（%d 簇）' % len(order))

# 统计
sizes = sorted((v['size'] for v in out['clusters'].values()), reverse=True)
unk = sum(1 for v in out['clusters'].values() if not v['confirmed_label'])
mixed = sum(1 for v in out['clusters'].values()
            if len(v['auto_votes']) > 1 and v['confirmed_label']
            and any(k != v['confirmed_label'] for k in v['auto_votes']))
cov = Counter()
for v in out['clusters'].values():
    if v['confirmed_label']:
        cov[v['confirmed_label']] += v['confirmed_n']
print('  簇数 %d / 未知簇 %d / 单张簇 %d / ≥6张簇 %d / 混簇 %d'
      % (len(order), unk, sum(1 for s in sizes if s == 1),
         sum(1 for s in sizes if s >= 6), mixed))
print('  已确认覆盖:', dict(cov))
json.dump({'n_clusters': len(order), 'unknown': unk, 'singles': sum(1 for s in sizes if s == 1),
           'ge6': sum(1 for s in sizes if s >= 6), 'mixed': mixed,
           'valid': valid_rows},
          io.open('data/tmp/v2_summary.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
