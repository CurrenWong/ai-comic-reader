# -*- coding: utf-8 -*-
"""三组并排对比：Q01 / Q04 / 清凝(Q05+Q06)。"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = json.load(open(os.path.join(ROOT, 'data', 'person_graph3.json'), encoding='utf-8'))
by = {p['id']: p for p in G['persons']}

groups = [
    ('Q01（你指为老君）', by['Q01']['members'][:4]),
    ('Q04（你指为老君）', by['Q04']['members'][:4]),
    ('Q05+Q06（你指为清凝）',
     (by['Q05']['members'][:2] + by['Q06']['members'][:2])),
]

CW, CH = 250, 300
W = CW * 4 + 20
H = len(groups) * (CH + 46) + 10
sheet = Image.new('RGB', (W, H), (252, 251, 248))
d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype('msyh.ttc', 22)
    f2 = ImageFont.truetype('msyh.ttc', 15)
except Exception:
    f = f2 = None

for gi, (title, files) in enumerate(groups):
    y = 10 + gi * (CH + 46)
    d.text((10, y), title, fill=(20, 20, 20), font=f)
    for i, fp in enumerate(files):
        x = 10 + i * CW
        full = os.path.join(ROOT, fp)
        tile = Image.new('RGB', (CW - 12, CH - 34), (238, 235, 228))
        if os.path.exists(full):
            im = Image.open(full).convert('RGB')
            im.thumbnail((CW - 18, CH - 42))
            tile.paste(im, ((tile.size[0] - im.size[0]) // 2, (tile.size[1] - im.size[1]) // 2))
        sheet.paste(tile, (x, y + 32))
        d.text((x + 2, y + CH - 4), os.path.basename(fp), fill=(150, 150, 150), font=f2)

out = os.path.join(ROOT, 'chars', 'q01_q04_qn.jpg')
sheet.save(out, quality=93)
print('->', out, sheet.size)
