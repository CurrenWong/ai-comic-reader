# -*- coding: utf-8 -*-
"""出「参考图 / 老君种子 / 无限种子」三行对照图，供人工确认老君↔无限是否已分对。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

seeds = json.load(open('data/truth_seeds.json', encoding='utf-8'))
desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 19)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
except Exception:
    font = small = ImageFont.load_default()

CELL = 130
refs = ['data/refs/wuxian_L1.jpg', 'data/refs/wuxian_L2.jpg',
        'data/refs/wuxian_L3.jpg', 'data/refs/wuxian_L4.jpg']

rows = [('你的参考图＝无限', [(f, '参考') for f in refs]),
        ('老君种子（新）', [(it['file'], it['desc']) for it in seeds['老君']]),
        ('无限种子（新）', [(it['file'], it['desc']) for it in seeds['无限']])]

W = 150 + CELL * 10
H = (CELL + 44) * len(rows)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for title, items in rows:
    d.text((6, y + 8), title, fill=(20, 20, 20), font=font)
    x = 150
    for f, lab in items:
        if os.path.exists(f):
            im = Image.open(f).convert('RGB')
            im.thumbnail((CELL - 8, CELL - 30))
            sheet.paste(im, (x + 4, y + 4))
        if title.startswith('参考'):
            d.rectangle([x + 2, y + 2, x + CELL - 4, y + CELL - 28],
                        outline=(230, 160, 30), width=3)
        d.text((x + 4, y + CELL - 26), 'p%s' % page_of.get(f, '—'),
               fill=(120, 120, 120), font=small)
        d.text((x + 4, y + CELL - 12), (lab or '')[:16], fill=(100, 100, 100), font=small)
        x += CELL
    d.line([(0, y + CELL + 36), (W, y + CELL + 36)], fill=(232, 232, 232))
    y += CELL + 44

sheet.save('data/tmp/wuxian_check.jpg', quality=93)
print('-> data/tmp/wuxian_check.jpg', sheet.size)
