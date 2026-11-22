# -*- coding: utf-8 -*-
"""把若干章的「人物表」画成图：每章一行 6 个代表头。"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, 'data', 'casts.json'), encoding='utf-8'))
OUT = os.path.join(ROOT, 'chars', 'img', 'cast_sheet.jpg')

want = sys.argv[1:] or ['二六 无限', '一二 医者', '二四 读书']
rows = [c for c in D['casts'] if any(w in c['chapter'] for w in want)]

CELL, IMG = 250, 200
sheet = Image.new('RGB', (CELL * 6 + 10, len(rows) * (IMG + 66) + 10), (252, 251, 248))
d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype('msyh.ttc', 16)
    f2 = ImageFont.truetype('msyh.ttc', 13)
except Exception:
    f = f2 = None

for ri, c in enumerate(rows):
    y = 8 + ri * (IMG + 66)
    d.text((8, y), '%s（%d 页 / %d 头）' % (c['chapter'], c['pages'], c['heads']), fill=(20, 20, 20), font=f)
    for ci, m in enumerate(c['cast']):
        x = ci * CELL + 4
        fp = os.path.join(ROOT, m['rep'])
        if os.path.exists(fp):
            im = Image.open(fp).convert('RGB')
            im.thumbnail((IMG - 6, IMG - 6))
            sheet.paste(im, (x, y + 22))
        d.text((x, y + IMG + 24), '第%d位 %d页/%d次' % (ci + 1, len(m['pages']), m['n']),
               fill=(20, 20, 20), font=f2)
        d.text((x, y + IMG + 42), (m['rep_desc'] or '')[:18], fill=(150, 80, 55), font=f2)
sheet.save(OUT, quality=90)
print('->', OUT, sheet.size)
