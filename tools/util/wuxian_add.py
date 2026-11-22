# -*- coding: utf-8 -*-
"""把 p542/p541 的无限并入，并检查同页是否还有他。"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

# 1) 找 p542 与 p541 上「深蓝发 + 头带」的头
TARGET = {541, 542}
rows = []
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    if int(r['page']) not in TARGET:
        continue
    for h in r['heads']:
        rows.append({'page': int(r['page']), 'panel': r['panel'],
                     'file': h['file'], 'desc': h.get('desc') or ''})

print('p541/542 上的头 %d 个：' % len(rows))
for r in rows:
    print('  p%-4d 格%-3s %s' % (r['page'], r['panel'], r['desc'][:50]))

add = [r['file'] for r in rows
       if ('蓝' in r['desc']) and any(k in r['desc'] for k in ('头带', '白带', '发带', '白布'))]
names = json.load(open('data/names_k.json', encoding='utf-8'))
wx = names.setdefault('无限', {'clusters': [], 'files': [], 'exclude': []})
for f in add:
    if f not in wx['files']:
        wx['files'].append(f)
json.dump(names, open('data/names_k.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n无限现有 %d 张' % len(wx['files']))

# 2) 出图确认
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception:
    font = ImageFont.load_default()

CELL = 150
n = len(wx['files'])
sheet = Image.new('RGB', (CELL * max(6, n), CELL + 24), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for i, f in enumerate(wx['files']):
    if not os.path.exists(f):
        continue
    t = Image.open(f).convert('RGB')
    t.thumbnail((CELL - 6, CELL - 18))
    sheet.paste(t, (i * CELL + 3, 3))
    d.text((i * CELL + 4, CELL + 2), os.path.basename(f)[:14], fill=(20, 20, 20), font=font)
sheet.save('data/tmp/wuxian_final.jpg', quality=92)
print('-> data/tmp/wuxian_final.jpg')
