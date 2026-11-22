# -*- coding: utf-8 -*-
"""按「蓝灰/蓝紫长发 + 高束髻 + 黑衣红边/立领」找无限。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

cl = {c['id']: c for c in json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))}

PLUS = [('高束髻', 3.0), ('束髻', 1.5), ('束发', 1.0), ('蓝灰', 2.5), ('蓝紫', 1.5),
        ('深蓝', 1.0), ('黑衣', 2.5), ('红边', 2.0), ('立领', 1.5), ('长发', 1.0)]
MINUS = [('胡须', 3.0), ('光头', 3.0), ('皱纹', 2.0), ('老', 1.0), ('尖耳', 1.0),
         ('双马尾', 2.0), ('双髻', 2.0), ('发簪', 1.0)]

hits = []
for cid, c in cl.items():
    for f, d in zip(c['files'], c['descs']):
        s = sum(w for k, w in PLUS if k in d) - sum(w for k, w in MINUS if k in d)
        if s >= 3.0:
            hits.append((s, cid, f, d, c['pages']))

print('命中 %d 个头' % len(hits))
by = {}
for s, cid, f, d, pages in hits:
    by.setdefault(cid, []).append((s, f, d))
rank = sorted(by.items(), key=lambda kv: -len(kv[1]))
for cid, lst in rank[:8]:
    print('  %s  命中 %2d/%2d  %s' % (cid, len(lst), cl[cid]['n'], lst[0][2][:44]))

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception:
    font = ImageFont.load_default()

CELL = 125
tops = rank[:6]
W = CELL * 8
H = (CELL + 24) * len(tops)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d0 = ImageDraw.Draw(sheet)
y = 0
for cid, lst in tops:
    d0.text((4, y + 2), '%s 命中%d/%d  %s' % (cid, len(lst), cl[cid]['n'], lst[0][2][:34]),
            fill=(25, 25, 25), font=font)
    for i, (_s, f, _d) in enumerate(lst[:8]):
        if not os.path.exists(f):
            continue
        t = Image.open(f).convert('RGB')
        t.thumbnail((CELL - 6, CELL - 6))
        sheet.paste(t, (i * CELL + 3, y + 22))
    y += CELL + 24
sheet.save('data/tmp/find_wuxian2.jpg', quality=92)
print('\n-> data/tmp/find_wuxian2.jpg')
