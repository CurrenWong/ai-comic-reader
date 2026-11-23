# -*- coding: utf-8 -*-
"""阈值扫描：看不同余弦距离阈值下的簇粒度，挑一个既不过粗也不过碎的点。"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist

os.chdir(r'D:\Project\AI_comic_reader')
PEOPLE = ['清凝', '老君', '无限', '玄离']
H4 = 'chars/temp/heads_v4/'


def load(tag):
    e = np.load('data/tmp/emb_%s.npy' % tag)
    f = [x.replace('\\', '/') for x in json.load(io.open('data/tmp/emb_%s.json' % tag,
                                                        encoding='utf-8'))]
    ex = 'data/tmp/emb_extra_%s.npy' % tag
    if os.path.exists(ex):
        e = np.vstack([e, np.load(ex)])
        f += [x.replace('\\', '/') for x in json.load(
            io.open(ex.replace('.npy', '.json'), encoding='utf-8'))]
    return {k: i for i, k in enumerate(f)}, e / np.linalg.norm(e, axis=1, keepdims=True)


si_idx, si = load('siglipbasepatch16224')
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
anch = defaultdict(list)
for p in PEOPLE:
    for e in final['person'][p]['entries']:
        f = e['file'].replace('\\', '/')
        if f.startswith(H4):
            anch[p].append(f)

Z = np.vstack([np.array([si[si_idx[f]] for f in heads]),
               np.array([si[si_idx[f]] for p in PEOPLE for f in anch[p]])])
tags = [None] * len(heads) + [p for p in PEOPLE for f in anch[p]]
print('样本 %d（头图 %d + 锚点 %d），算一次 linkage ...' % (len(Z), len(heads), len(tags) - len(heads)))
Zl = linkage(pdist(Z, metric='cosine'), method='average')

print('\n%-8s %-8s %8s %10s %12s %14s' % ('距离', '相似度', '簇数', '含锚点簇',
                                          '最大簇', '>1人簇'))
for D in [0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20, 0.25]:
    lab = fcluster(Zl, t=D, criterion='distance')
    g = defaultdict(list)
    for i, l in enumerate(lab):
        g[l].append(i)
    mixed = 0
    has = 0
    for l, idxs in g.items():
        ts = {tags[i] for i in idxs if tags[i]}
        if ts:
            has += 1
        if len(ts) > 1:
            mixed += 1
    sizes = sorted((len(v) for v in g.values()), reverse=True)
    print('%-8.2f %-8.2f %8d %10d %12d %14d'
          % (D, 1 - D, len(g), has, sizes[0], mixed))

# 选定阈值下的分布
D = 0.12
lab = fcluster(Zl, t=D, criterion='distance')
g = defaultdict(list)
for i, l in enumerate(lab):
    g[l].append(i)
info = []
for l, idxs in g.items():
    ts = Counter(tags[i] for i in idxs if tags[i])
    info.append((l, len(idxs), dict(ts)))
info.sort(key=lambda x: -x[1])
print('\n选定阈值 %.2f（相似度 %.2f）：%d 簇' % (D, 1 - D, len(g)))
print('最大的 20 个簇：')
for l, n, ts in info[:20]:
    print('  簇%-6d %4d 张  %s' % (l, n, ts or '（无锚点）'))
np.save('data/clusters/_lab_012.npy', lab)
json.dump([{'cluster': int(l), 'n': n, 'anchor': ts} for l, n, ts in info],
          io.open('data/clusters/_sweep_012.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
