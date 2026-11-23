# -*- coding: utf-8 -*-
"""诊断：簇质心相似度为何对"同人/异人"无区分（是不是抽样抽错/质心平均掉了信号）。"""
import io
import json
import os
from collections import defaultdict
from itertools import combinations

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
ORIG_SRC = ('确认图(679ac59种子)', '用户点名(heads_v4)')
orig = [e['file'].replace('\\', '/') for p in PEOPLE
        for e in final['person'][p]['entries']
        if e['file'].startswith(H4) and e['source'] in ORIG_SRC]
Z = np.vstack([np.array([si[si_idx[f]] for f in heads]),
               np.array([si[si_idx[f]] for f in orig])])
lab = fcluster(linkage(pdist(Z, metric='cosine'), method='average'),
               t=0.10, criterion='distance')
mem = defaultdict(list)
for i, l in enumerate(lab[:len(heads)]):
    mem[l].append(heads[i])


def cen(fs):
    V = np.array([si[si_idx[f]] for f in fs])
    c = V.mean(axis=0)
    return c / (np.linalg.norm(c) + 1e-9)


print('=== 已知三个已确认簇的质心互相相似度（应低才对）===')
for a, b in [(1294, 1346), (1294, 1153), (1346, 1153)]:
    print('  簇%d ~ 簇%d : %.3f（%d 张 / %d 张）'
          % (a, b, float(cen(mem[a]) @ cen(mem[b])), len(mem[a]), len(mem[b])))

print('\n=== 清凝的簇：1294 vs 其人其他簇（真同人，应高）===')
q_ids = [l for l in mem if any(f in {e['file'] for e in final['person']['清凝']['entries']}
                               for f in mem[l])]
for l in q_ids:
    if l == 1294:
        continue
    print('  簇%d ~ 1294: %.3f（%d 张）'
          % (l, float(cen(mem[l]) @ cen(mem[1294])), len(mem[l])))

print('\n=== 图像层面：个体间相似度 vs 质心相似度 ===')


def img_cross(a, b):
    A = np.array([si[si_idx[f]] for f in mem[a]])
    B = np.array([si[si_idx[f]] for f in mem[b]])
    S = A @ B.T
    return float(S.max(axis=1).mean()), float(S.mean())


for a, b in [(538, 537), (535, 532), (667, 626), (1112, 1115), (1294, 1346),
             (1294, 1153)]:
    mx, mn = img_cross(a, b)
    print('  簇%-5d~%-5d 逐图最近邻均值 %.3f  逐图全对均值 %.3f  质心 %.3f'
          % (a, b, mx, mn, float(cen(mem[a]) @ cen(mem[b]))))

print('\n=== 簇内心跳：各簇内部逐图最近邻均值（同人簇应显著更高）===')
for l in [1294, 1346, 1153, 667, 538, 1112, 1302, 1103, 1041, 535, 537, 626, 663]:
    A = np.array([si[si_idx[f]] for f in mem[l]])
    S = A @ A.T
    np.fill_diagonal(S, np.nan)
    print('  簇%-5d %3d 张  内部最近邻均值 %.3f  内部平均 %.3f'
          % (l, len(mem[l]), float(np.nanmax(S, axis=1).mean()),
             float(np.nanmean(S))))
