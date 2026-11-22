# -*- coding: utf-8 -*-
"""人物表：统计 + 出图（等高单元格、留白不溢出）。"""
import json
import os
import sys
from collections import Counter

from PIL import Image, ImageDraw, ImageFont


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

SRC = os.environ.get('SRC', os.path.join(ROOT, 'data', 'person_graph3.json'))
D = json.load(open(SRC, encoding='utf-8'))
ps = D['persons']
OUT = os.path.join(ROOT, 'chars', 'img', 'person_table.jpg')
TOPN = int(sys.argv[1]) if len(sys.argv) > 1 else 24

dist = Counter()
for p in ps:
    n = len(p['pages'])
    dist['≥10页' if n >= 10 else '5-9页' if n >= 5 else '3-4页' if n >= 3 else '2页' if n == 2 else '1页'] += 1
print('人物总数', len(ps))
for k in ['≥10页', '5-9页', '3-4页', '2页', '1页']:
    print('  %-6s %3d 人' % (k, dist[k]))
print('≥3 页（有戏份）:', sum(1 for p in ps if len(p['pages']) >= 3))

COLS, CW, IH, LH = 4, 300, 260, 56
rows = (TOPN + COLS - 1) // COLS
sheet = Image.new('RGB', (COLS * CW + 12, rows * (IH + LH) + 12), (252, 251, 248))
try:
    f = ImageFont.truetype('msyh.ttc', 17)
    f2 = ImageFont.truetype('msyh.ttc', 13)
except Exception:
    f = f2 = None

for i, p in enumerate(ps[:TOPN]):
    x = 6 + (i % COLS) * CW
    y = 6 + (i // COLS) * (IH + LH)
    fp = os.path.join(ROOT, p['rep'])
    if os.path.exists(fp):
        im = Image.open(fp).convert('RGB')
        im.thumbnail((CW - 16, IH - 10))
        tile = Image.new('RGB', (CW - 16, IH - 10), (238, 235, 228))
        tile.paste(im, ((tile.size[0] - im.size[0]) // 2, (tile.size[1] - im.size[1]) // 2))
        sheet.paste(tile, (x + 4, y + 2))
    d = ImageDraw.Draw(sheet)
    d.text((x + 4, y + IH + 2), '%s  %d章/%d页' % (p['id'], p['n_chapters'], len(p['pages'])),
           fill=(20, 20, 20), font=f)
    d.text((x + 4, y + IH + 24), (p['rep_desc'] or '')[:20], fill=(150, 80, 55), font=f2)
    d.line([(x, y + IH + LH - 8), (x + CW - 14, y + IH + LH - 8)], fill=(232, 228, 218))
sheet.save(OUT, quality=90)
print('->', OUT, sheet.size)
