# -*- coding: utf-8 -*-
"""点名表：把待命名条目按出现页数排序，拼成一张可直接读的图。"""
import json
import os
import sys
from PIL import Image, ImageDraw, ImageFont


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

G = json.load(open(os.path.join(ROOT, 'data', 'chars', 'gallery.json'), encoding='utf-8'))

MIN_PAGES = int(sys.argv[1]) if len(sys.argv) > 1 else 5
TOP = int(sys.argv[2]) if len(sys.argv) > 2 else 12
OFF = int(sys.argv[3]) if len(sys.argv) > 3 else 0
OUT = os.path.join(ROOT, 'chars', 'gallery_sheet%s.jpg' % ('' if OFF == 0 else '_%d' % OFF))

COLS, CELL_W, IMG_H, LAB_H = 2, 420, 240, 56
THUMB_W = (CELL_W - 12) // 3

ps = [p for p in G['persons'] if not p['name'] and len(p['pages']) >= MIN_PAGES]
ps.sort(key=lambda p: (-len(p['pages']), -p['n']))
ps = ps[OFF:OFF + TOP]
rows = (len(ps) + COLS - 1) // COLS
sheet = Image.new('RGB', (COLS * CELL_W + 16, rows * (IMG_H + LAB_H) + 12), (252, 251, 248))
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype('msyh.ttc', 15)
    font2 = ImageFont.truetype('msyh.ttc', 13)
except Exception:
    font = font2 = None

for i, p in enumerate(ps):
    cx = 8 + (i % COLS) * CELL_W
    cy = 8 + (i // COLS) * (IMG_H + LAB_H)
    for j, s in enumerate(p['samples'][:3]):
        fp = os.path.join(ROOT, s['file'])
        if not os.path.exists(fp):
            continue
        im = Image.open(fp).convert('RGB')
        im.thumbnail((THUMB_W - 4, IMG_H - 4))
        sheet.paste(im, (cx + j * THUMB_W + 2, cy + (IMG_H - im.size[1]) // 2))
    d.text((cx + 2, cy + IMG_H + 2), '%s · %d页/%d次' % (p['pid'], len(p['pages']), p['n']),
           fill=(20, 20, 20), font=font)
    d.text((cx + 2, cy + IMG_H + 24), '%s｜%s' % (p['chapter'][:7], p['appearance'][:32]),
           fill=(150, 80, 55), font=font2)
    d.line([(cx, cy + IMG_H + LAB_H - 6), (cx + CELL_W - 8, cy + IMG_H + LAB_H - 6)],
           fill=(230, 226, 216))

sheet.save(OUT, quality=90)
print('候选 %d -> %s %s' % (len(ps), OUT, sheet.size))
