# -*- coding: utf-8 -*-
"""检查人头裁图的实际内容：尺寸、黑边占比。"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

files = ['chars/heads/p0146_5_2.jpg', 'chars/heads/p0023_3_2.jpg',
         'chars/heads/p0019_3_1.jpg', 'chars/heads/p0033_2_7.jpg']
for f in files:
    im = Image.open(f).convert('RGB')
    w, h = im.size
    px = im.load()
    dark = tot = 0
    for y in range(0, h, 6):
        for x in range(0, w, 6):
            r, g, b = px[x, y]
            tot += 1
            if r < 18 and g < 18 and b < 18:
                dark += 1
    print('%-28s %dx%d  纯黑占比 %.0f%%' % (f, w, h, 100.0 * dark / tot))
