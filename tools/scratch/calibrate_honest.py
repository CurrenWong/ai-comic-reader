# -*- coding: utf-8 -*-
"""诚实标定：标注 229 条严格留一下，扫三种统计量 × 门限，找「精度≥95% 时召回最大」的操作点。
   S1 = 类内 top3 均值（留一）
   S2 = 最近锚点原始相似度（留一）
   S3 = 类质心相似度（留一）
"""
import io
import json
import os
from collections import Counter

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
CHARS = sorted(set(ident.values()))
lab, labn = [], []
for f in hf:
    if f in ident:
        lab.append(hidx[f])
        labn.append(ident[f])
lab = np.array(lab)
labn = np.array(labn)
print('标注 %d 条：%s' % (len(lab), dict(Counter(labn))))

IDX = {c: lab[labn == c] for c in CHARS}
OWN = {c: {int(i): k for k, i in enumerate(IDX[c])} for c in CHARS}


def scores(i, q):
    """返回三种统计量各自的 {角色: 分数}（全部留一：若 i 属于该类则剔除自身）"""
    s1, s2, s3 = {}, {}, {}
    for c in CHARS:
        V = H[IDX[c]] @ q
        if i in OWN[c]:
            V = np.delete(V, OWN[c][i])
        s1[c] = float(np.sort(V)[-3:].mean())
        s2[c] = float(V.max())
        s3[c] = float((H[IDX[c]].sum(0) / len(IDX[c]) -
                       0) @ q) if False else float(
            (H[IDX[c]].sum(0) - (q if i in OWN[c] else 0)) @ q /
            max(1, len(IDX[c]) - (1 if i in OWN[c] else 0)))
    return s1, s2, s3


S = {k: [] for k in ('s1', 's2', 's3')}
truth = []
for i in lab:
    q = H[i]
    a, b, c = scores(int(i), q)
    S['s1'].append(a); S['s2'].append(b); S['s3'].append(c)
    truth.append(labn[int(np.where(lab == i)[0][0])])
truth = np.array(truth)

print('\n统计量    门限   判出   判对   串角色   精度     召回')
best = {}
for key, name in [('s1', 'top3均值'), ('s2', '最近锚点'), ('s3', '质心')]:
    sc = np.array([[d[c] for c in CHARS] for d in S[key]])
    for tau in (0.80, 0.83, 0.85, 0.87, 0.88, 0.89, 0.90, 0.91, 0.92, 0.93, 0.94, 0.95):
        pick = sc.argmax(1)
        ok = sc.max(1) >= tau
        n = int(ok.sum())
        good = int((pick[ok] == np.array([list(CHARS).index(t) for t in truth[ok]])).sum())
        prec = good / n if n else 0
        rec = good / len(truth)
        flag = ''
        if prec >= 0.95 and (name not in best or rec > best[name][1]):
            best[name] = (tau, rec, prec, n)
            flag = '  <= 精度≥95% 最优'
        print('%-9s %.2f  %4d  %4d   %4d   %.1f%%   %.1f%%%s'
              % (name, tau, n, good, n - good, 100 * prec, 100 * rec, flag))
print('\n精度≥95% 时的最优操作点：')
for name, (tau, rec, prec, n) in best.items():
    print('  %-9s 门限 %.2f → 判出 %d 张，精度 %.1f%%，召回 %.1f%%' % (name, tau, n,
                                                                  100 * prec, 100 * rec))
json.dump({k: {'tau': v[0], 'recall': v[1], 'prec': v[2], 'n': v[3]}
           for k, v in best.items()},
          io.open('data/tmp/operating_points.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
