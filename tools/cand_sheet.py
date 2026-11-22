# -*- coding: utf-8 -*-
"""给候选编号出并排图，便于确认谁是无限。"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = json.load(open(os.path.join(ROOT, 'data', 'person_graph3.json'), encoding='utf-8'))
by = {p['id']: p for p in G['persons']}
ids = sys.argv[1].split(',')
OUT = os.path.join(ROOT, 'chars', 'cand_%s.jpg' % '_'.join(ids))

CW, CH = 230, 280
W = CW * 6 + 16
H = len(ids) * (CH + 40) + 10
sheet = Image.new('RGB', (W, H), (252, 251, 248))
d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype('msyh.ttc', 20)
    f2 = ImageFont.truetype('msyh.ttc', 14)
except Exception:
    f = f2 = None

for gi, pid in enumerate(ids):
    p = by[pid]
    y = 8 + gi * (CH + 40)
    d.text((10, y), '%s ｜ %d章/%d页 ｜ %s' % (pid, p['n_chapters'], len(p['pages']),
                                              (p['rep_desc'] or '')[:40]), fill=(20, 20, 20), font=f)
    for i, fp in enumerate(p['members'][:6]):
        x = 10 + i * CW
        tile = Image.new('RGB', (CW - 12, CH - 34), (238, 235, 228))
        full = os.path.join(ROOT, fp)
        if os.path.exists(full):
            im = Image.open(full).convert('RGB')
            im.thumbnail((CW - 18, CH - 44))
            tile.paste(im, ((tile.size[0] - im.size[0]) // 2, (tile.size[1] - im.size[1]) // 2))
        sheet.paste(tile, (x, y + 30))
        d.text((x + 2, y + CH - 4), os.path.basename(fp)[:18], fill=(150, 150, 150), font=f2)
sheet.save(OUT, quality=93)
print('->', OUT, sheet.size)
for pid in ids:
    p = by[pid]
    print(pid, 'pages', p['pages'])
