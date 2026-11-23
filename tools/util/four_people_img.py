# -*- coding: utf-8 -*-
"""出「四人区分效果」大图：每人一行，横向排列代表头图。

用法：python tools/util/four_people_img.py [人物名 ...]
输出：data/tmp/four_people.jpg
"""
import io
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

_tf = json.load(open('data/truth_final.json', encoding='utf-8'))
pf = {k: v['files'] for k, v in _tf['person'].items()}
page_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        page_of.setdefault(h['file'], int(r['page']))

ORDER = sys.argv[1:] or ['无限', '老君', '玄离', '清凝']
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    font = small = ImageFont.load_default()

PER = 14
CELL = 120
W = 150 + CELL * PER
H = (CELL + 34) * len(ORDER)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)

y = 0
for person in ORDER:
    fs = pf.get(person, [])
    step = max(1, len(fs) // PER)
    picked = fs[::step][:PER]
    pages = sorted({page_of.get(f) for f in fs if f in page_of})
    d.text((6, y + 6), person, fill=(20, 20, 20), font=font)
    d.text((6, y + 34), '%d 张 / %d 页' % (len(fs), len(pages)),
           fill=(110, 110, 110), font=small)
    if pages:
        d.text((6, y + 56), '起 p%d' % pages[0], fill=(110, 110, 110), font=small)
    x = 150
    for f in picked:
        if not os.path.exists(f):
            continue
        im = Image.open(f).convert('RGB')
        im.thumbnail((CELL - 8, CELL - 8))
        sheet.paste(im, (x, y + 6))
        d.text((x + 2, y + CELL - 14), 'p%d' % page_of.get(f, 0),
               fill=(120, 120, 120), font=small)
        x += CELL
    d.line([(0, y + CELL + 30), (W, y + CELL + 30)], fill=(230, 230, 230))
    y += CELL + 34

out = 'data/tmp/four_people.jpg'
sheet.save(out, quality=93)
print('-> %s %s' % (out, sheet.size))
