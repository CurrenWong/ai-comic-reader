# -*- coding: utf-8 -*-
"""对比：K06 里的「蓝眼」候选 vs K02（清凝）代表图。"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
cl = {c['id']: c for c in json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))}

cands = [i for i, d in enumerate(cl['K06']['descs'])
         if ('蓝瞳' in d or '蓝绿' in d or '大圆眼' in d) and '尖耳' not in d]
print('K06 蓝眼无尖耳候选：', [i + 1 for i in cands])

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception:
    font = ImageFont.load_default()

rows = [
    ('K02 清凝', cl['K02']['files'][:6], cl['K02']['descs'][:6]),
    ('K06 候选', [cl['K06']['files'][i] for i in cands],
     [cl['K06']['descs'][i] for i in cands]),
    ('K07 清凝?', cl['K07']['files'][:6], cl['K07']['descs'][:6]),
]
CELL = 130
W = CELL * 7
H = (CELL + 26) * len(rows)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for title, files, descs in rows:
    d.text((4, y + 3), title + '  ' + (descs[0][:34] if descs else ''), fill=(20, 20, 20), font=font)
    for i, f in enumerate(files[:7]):
        if not os.path.exists(f):
            continue
        t = Image.open(f).convert('RGB')
        t.thumbnail((CELL - 6, CELL - 6))
        sheet.paste(t, (i * CELL + 3, y + 22))
        d.text((i * CELL + 6, y + 24), str(i + 1), fill=(200, 0, 0), font=font)
    y += CELL + 26
sheet.save('data/tmp/k06_candidates.jpg', quality=92)
print('-> data/tmp/k06_candidates.jpg')
