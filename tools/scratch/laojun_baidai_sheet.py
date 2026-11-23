# -*- coding: utf-8 -*-
"""把「老君桶里含白带/白纹」的图单独拼出来，供用户判断是否应改判为无限。

不改真值表，只出图。
"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

truth = json.load(open('data/truth_v3.json', encoding='utf-8'))
assign = truth['assign']
desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

WHITE = ['白带', '白纹', '白色头带', '白色发带', '白色布带', '白色额带']
rows = []
for f, v in assign.items():
    if v[0] != '老君':
        continue
    d = desc_of.get(f, '')
    if any(k in d for k in WHITE):
        rows.append((f, page_of.get(f), d))

rows.sort(key=lambda r: r[1])
print('老君桶里含白带/白纹：%d 张' % len(rows))

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
except Exception:
    font = small = ImageFont.load_default()

CELL = 132
COLS = 10
nr = (len(rows) + COLS - 1) // COLS
sheet = Image.new('RGB', (COLS * CELL, 34 + nr * (CELL + 24)), (255, 255, 255))
d = ImageDraw.Draw(sheet)
d.text((6, 6), '老君桶中含「白带/白纹」的 %d 张 —— 你的无限参考图正是白额带，这批要不要改判？'
       % len(rows), fill=(200, 0, 0), font=font)
for i, (f, pg, ds) in enumerate(rows):
    x = (i % COLS) * CELL
    y = 34 + (i // COLS) * (CELL + 24)
    if os.path.exists(f):
        im = Image.open(f).convert('RGB')
        im.thumbnail((CELL - 8, CELL - 8))
        sheet.paste(im, (x + 4, y + 4))
    d.text((x + 4, y + CELL - 20), 'p%s' % pg, fill=(120, 120, 120), font=small)
    d.text((x + 4, y + CELL - 6), ds[:15], fill=(100, 100, 100), font=small)
sheet.save('data/tmp/laojun_baidai.jpg', quality=93)
print('-> data/tmp/laojun_baidai.jpg', sheet.size)
for f, pg, ds in rows:
    print('  p%-5s %s' % (pg, ds[:36]))
