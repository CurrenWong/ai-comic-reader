# -*- coding: utf-8 -*-
"""复算 0.90 聚类并列出无锚点大簇的成员（供人工核对）。"""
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
anch, tags = [], []
for p in PEOPLE:
    for e in final['person'][p]['entries']:
        f = e['file'].replace('\\', '/')
        if f.startswith(H4):
            anch.append(f)
            tags.append(p)

Z = np.vstack([np.array([si[si_idx[f]] for f in heads]),
               np.array([si[si_idx[f]] for f in anch])])
lab = fcluster(linkage(pdist(Z, metric='cosine'), method='average'),
               t=0.10, criterion='distance')
mem, a_tag = defaultdict(list), defaultdict(Counter)
for i, l in enumerate(lab[:len(heads)]):
    mem[l].append(heads[i])
for i, l in enumerate(lab[len(heads):]):
    a_tag[l][tags[i]] += 1

unk = sorted((l for l in mem if not a_tag[l]), key=lambda l: -len(mem[l]))
out = []
print('无锚点簇（成员 ≥10）：')
for l in unk:
    fs = sorted(mem[l])
    if len(fs) < 10:
        continue
    pages = sorted({int(os.path.basename(f)[:4]) for f in fs})
    out.append({'cluster': int(l), 'n': len(fs), 'pages': pages, 'files': fs})
    print('  簇%-5d %3d 张  %2d 页  %s' % (l, len(fs), len(pages),
                                          os.path.basename(fs[0])))
    print('        页：%s' % ' '.join('p%d' % x for x in pages[:24]))
    print('        文件：%s' % ' '.join(os.path.basename(f)[:9] for f in fs[:14]))
json.dump(out, io.open('data/clusters/unknown_clusters.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/clusters/unknown_clusters.json（%d 个簇）' % len(out))
