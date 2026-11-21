# -*- coding: utf-8 -*-
"""把长条点名表切成两段，便于手机查看。"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(ROOT, 'chars', 'name_sheet.jpg')
im = Image.open(src)
W, H = im.size
# 按行高切：每 7 个簇一段
ROWS = 7
row_h = 354
for k in range(0, (H // row_h) + 1, ROWS):
    y0 = 8 + k * row_h - 8
    y1 = min(H, 8 + (k + ROWS) * row_h)
    if y1 - y0 < 100:
        break
    part = im.crop((0, max(0, y0), W, y1))
    out = os.path.join(ROOT, 'chars', 'name_sheet_%d.jpg' % (k // ROWS + 1))
    part.save(out, quality=90)
    print(out, part.size)
