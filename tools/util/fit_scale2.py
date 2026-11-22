# -*- coding: utf-8 -*-
"""自动拟合格框的缩放系数：框边界应落在白色格隙上。

对候选 S，把 bbox/S 换成页面像素，取框四条边上的平均亮度（越白越好）。
"""
import io
import json
import os

import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}

# 注意：panels.jsonl 已被迁移成 0-1000，这里用 pages.vlm.jsonl 的原始值
by_file = {e['file']: e['page'] for e in idx.values()}
raw = {}
for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(line)
    pg = by_file.get(r['file'])
    raw[pg] = r['vlm'].get('panels') or []

pages = [p for p in (3, 15, 19, 23, 43, 146) if p in raw and p in idx]


def edge_whiteness(im, box):
    H, W = im.shape
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, min(W - 2, x0)), max(0, min(H - 2, y0))
    x1, y1 = max(1, min(W - 1, x1)), max(1, min(H - 1, y1))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return 0.0
    top = im[y0, x0:x1].mean()
    bot = im[y1 - 1, x0:x1].mean()
    left = im[y0:y1, x0].mean()
    right = im[y0:y1, x1 - 1].mean()
    return float((top + bot + left + right) / 4)


best = []
for S in [2.0 + 0.05 * i for i in range(31)]:
    vals = []
    for pg in pages:
        im = np.array(Image.open(idx[pg]['file']).convert('L'), dtype=float)
        W = idx[pg]['size'][0]
        for pn in raw[pg]:
            b = pn.get('bbox')
            if not b:
                continue
            x, y, w, h = b
            vals.append(edge_whiteness(im, [x / S, y / S, (x + w) / S, (y + h) / S]))
    if vals:
        best.append((sum(vals) / len(vals), S, len(vals)))

best.sort(reverse=True)
print('边亮度排名（越高越贴合白色格隙）：')
for v, S, n in best[:8]:
    print('  S=%.2f  平均边亮度 %.1f  (样本 %d)' % (S, v, n))
