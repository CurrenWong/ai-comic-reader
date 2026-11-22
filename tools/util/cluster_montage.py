# -*- coding: utf-8 -*-
"""把每个簇的成员裁图拼在一起，肉眼判断是否同一人。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

cl = json.load(open('data/tmp/clusters_v4.json', encoding='utf-8'))
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
except Exception:
    font = ImageFont.load_default()

CELL = 120
tops = [c for c in cl if c['n'] >= 2][:8]
W = CELL * 8
H = (CELL + 26) * len(tops)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for k, c in enumerate(tops, 1):
    d.text((4, y + 3), '#%d  %d 个  页 %s' % (k, c['n'], c['pages'][:9]),
           fill=(30, 30, 30), font=font)
    for i, f in enumerate(c['files'][:8]):
        if not os.path.exists(f):
            continue
        t = Image.open(f).convert('RGB')
        t.thumbnail((CELL - 6, CELL - 6))
        sheet.paste(t, (i * CELL + 3, y + 22))
    y += CELL + 26
sheet.save('data/tmp/v4_clusters.jpg', quality=92)
print('-> data/tmp/v4_clusters.jpg  共 %d 个多成员簇' % len(tops))
