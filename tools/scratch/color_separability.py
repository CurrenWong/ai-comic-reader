# -*- coding: utf-8 -*-
"""检验「发色可区分无限/老君」：统计两组已确认样本的发色分布与可分性。"""
import io
import json
import os

import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of.setdefault(h['file'], h.get('desc') or '')


def hair_rgb(path):
    """取头部上半区里「有色且不暗」的像素中位数。"""
    im = Image.open(path).convert('RGB').resize((64, 64))
    a = np.array(im).astype(float)
    top = a[:30]
    mx = top.max(axis=2)
    mn = top.min(axis=2)
    m = (mx - mn > 20) & (mx > 60) & (mx < 235)
    if m.sum() < 40:
        m = (mx > 60) & (mx < 235)
    if m.sum() < 20:
        return None
    return np.median(top[m], axis=0)


pf = json.load(open('data/names_k_files.json', encoding='utf-8'))


def stat(files, label):
    vals, unb = [], []
    for f in files:
        if not os.path.exists(f):
            continue
        v = hair_rgb(f)
        if v is None:
            continue
        vals.append(v)
        d = desc_of.get(f, '')
        if not any(b in d for b in ('头带', '额带', '白带', '黑带', '绷带')):
            unb.append(v)
    if not vals:
        print(label, '无样本')
        return None
    arr = np.array(vals)
    med = np.median(arr, axis=0)
    mx, mn = arr.max(axis=1), arr.min(axis=1)
    print('%-4s 全部 %3d 张：中位 RGB(%3d,%3d,%3d)  蓝分量中位 %3d  饱和度中位 %.0f%%'
          % (label, len(vals), med[0], med[1], med[2],
             np.median(arr[:, 2]), np.median((mx - mn) / np.maximum(1, mx)) * 100))
    if unb:
        u = np.array(unb)
        um = np.median(u, axis=0)
        umx = np.median(u.max(axis=1))
        umn = np.median(u.min(axis=1))
        print('     无绑带 %3d 张：中位 RGB(%3d,%3d,%3d)  饱和度中位 %.0f%%'
              % (len(unb), um[0], um[1], um[2], (umx - umn) / max(1, umx) * 100))
    return arr


a = stat(pf.get('无限', []), '无限')
b = stat(pf.get('老君', []), '老君')
c = stat(pf.get('玄离', []), '玄离')

if a is not None and b is not None:
    # 用蓝分量与饱和度两个维度做简单可分性检验
    def feat(x):
        mx = x.max(axis=1)
        mn = x.min(axis=1)
        return np.stack([x[:, 2], (mx - mn) / np.maximum(1, mx)], axis=1)

    fa, fb = feat(a), feat(b)
    for i, nm in enumerate(['蓝分量', '饱和度']):
        lo_a, hi_a = np.percentile(fa[:, i], [10, 90])
        lo_b, hi_b = np.percentile(fb[:, i], [10, 90])
        inside_a = ((fa[:, i] >= lo_b) & (fa[:, i] <= hi_b)).mean()
        inside_b = ((fb[:, i] >= lo_a) & (fb[:, i] <= hi_a)).mean()
        print('\n%s：无限 P10-P90=[%.0f,%.0f]，老君 P10-P90=[%.0f,%.0f]'
              % (nm, lo_a, hi_a, lo_b, hi_b))
        print('   落在对方区间：无限 %.0f%%，老君 %.0f%%' % (inside_a * 100, inside_b * 100))
