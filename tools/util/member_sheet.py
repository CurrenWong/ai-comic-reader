# -*- coding: utf-8 -*-
"""把某个簇的成员头逐张放大并标注文件名，用于人工拆分。"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

G = json.load(open(os.path.join(ROOT, 'data', 'person_graph3.json'), encoding='utf-8'))
by = {p['id']: p for p in G['persons']}
pid = sys.argv[1]
OUT = os.path.join(ROOT, 'chars', 'members_%s.jpg' % pid)

members = by[pid]['members']
CW, CH = 330, 400
cols = 3
rows = (len(members) + cols - 1) // cols
sheet = Image.new('RGB', (cols * CW + 12, rows * (CH + 60) + 12), (252, 251, 248))
d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype('msyh.ttc', 20)
    f2 = ImageFont.truetype('msyh.ttc', 15)
except Exception:
    f = f2 = None

for i, fp in enumerate(members):
    x = 6 + (i % cols) * CW
    y = 6 + (i // cols) * (CH + 60)
    full = os.path.join(ROOT, fp)
    if os.path.exists(full):
        im = Image.open(full).convert('RGB')
        im.thumbnail((CW - 16, CH - 12))
        sheet.paste(im, (x + (CW - 16 - im.size[0]) // 2, y))
    d.text((x + 4, y + CH - 2), '%d. %s' % (i + 1, os.path.basename(fp)),
           fill=(190, 60, 40), font=f)
    d.text((x + 4, y + CH + 22), (by[pid]['rep_desc'] or '')[:30], fill=(110, 110, 110), font=f2)

sheet.save(OUT, quality=93)
print('->', OUT, sheet.size)
for i, fp in enumerate(members, 1):
    print(i, fp)
