# -*- coding: utf-8 -*-
"""同门限对照：补锚前 vs 补锚后（固定 SigLIP 门限 0.908 / margin 0.01，避免门限漂移造成的假象）。"""
import io
import json
import os
from collections import Counter

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
PERSONS = ['清凝', '老君', '无限', '玄离', '明王']
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy')
hidx = {f: i for i, f in enumerate(hf)}


def load(path):
    T = json.load(io.open(path, encoding='utf-8'))
    pools = {}
    for p in PERSONS:
        ids = [hidx[e['file']] for e in T['person'][p]['entries'] if e['file'] in hidx]
        pools[p] = (np.array(sorted(set(ids))), set(ids))
    return T, pools


def run(pools, floor=0.908, margin_min=0.01):
    sims = np.stack([(H @ H[pools[p][0]].T).max(axis=1) for p in PERSONS], 1)
    o = np.argsort(-sims, 1)
    best = sims[np.arange(len(hf)), o[:, 0]]
    second = sims[np.arange(len(hf)), o[:, 1]]
    sel = (best >= floor) & ((best - second) >= margin_min)
    lab = np.array([PERSONS[i] for i in o[:, 0]])
    return sel, lab, best


oldT, oldP = load('data/tmp/truth_final.before_user_labels.json')
newT, newP = load('data/truth_final.json')
so, lo, bo = run(oldP)
sn, ln, bn = run(newP)

print('锚点数  补前: ' + '  '.join('%s=%d' % (p, len(oldP[p][0])) for p in PERSONS))
print('        补后: ' + '  '.join('%s=%d' % (p, len(newP[p][0])) for p in PERSONS))
print('\n固定门限 sim≥0.908 & margin≥0.01：')
print('  覆盖  补前 %d 张 (%.1f%%)   补后 %d 张 (%.1f%%)   Δ %+.1f 个百分点'
      % (so.sum(), 100 * so.mean(), sn.sum(), 100 * sn.mean(),
         100 * (sn.mean() - so.mean())))
for p in PERSONS:
    a = int(((lo == p) & so).sum())
    b = int(((ln == p) & sn).sum())
    print('  %-4s %4d → %4d  (%+d)' % (p, a, b, b - a))
print('\n无限：补前能认出的 %d 张里，补后仍认作无限的 %d 张；补后新增认作无限 %d 张'
      % (int(((lo == '无限') & so).sum()),
         int(((ln == '无限') & sn) & (lo == '无限')).sum() if False else
         int(((ln == '无限') & sn & (lo == '无限')).sum()),
         int(((ln == '无限') & sn & (lo != '无限')).sum())))
print('老君/无限互换：补前判老君后判无限 %d 张；反向 %d 张'
      % (int(((lo == '老君') & so & (ln == '无限')).sum()),
         int(((lo == '无限') & so & (ln == '老君')).sum())))
print('清凝/无限互换：补前判清凝后判无限 %d 张' % int(((lo == '清凝') & so & (ln == '无限')).sum()))

# 无限专项：补前被判成别的、补后判成无限的（这些就是新锚点带来的收益）
gain = int(((ln == '无限') & sn & (lo != '无限')).sum())
loss = int(((lo == '无限') & so & (ln != '无限')).sum())
print('\n无限：新增认出 %d 张，丢失 %d 张，净 %+d' % (gain, loss, gain - loss))
json.dump({'before': {'cover': int(so.sum()), 'pct': round(100 * float(so.mean()), 1),
                      'dist': {p: int(((lo == p) & so).sum()) for p in PERSONS}},
           'after': {'cover': int(sn.sum()), 'pct': round(100 * float(sn.mean()), 1),
                     'dist': {p: int(((ln == p) & sn).sum()) for p in PERSONS}},
           'wuxian_gain': gain, 'wuxian_loss': loss},
          io.open('data/tmp/before_after.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n写出 data/tmp/before_after.json')
