# -*- coding: utf-8 -*-
"""列出 p227/228/230 上所有头，挑出「无限」候选（深蓝发 + 白布/白带）。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

PAGES = {227, 228, 230}
rows = []
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    if int(r['page']) not in PAGES:
        continue
    for h in r['heads']:
        rows.append({'page': int(r['page']), 'panel': r['panel'], 'file': h['file'],
                     'desc': h.get('desc') or '', 'size': h['size']})

print('三页共 %d 个头：' % len(rows))
for r in rows:
    mark = '★' if ('深蓝' in r['desc'] or '蓝' in r['desc']) and \
                 any(k in r['desc'] for k in ('白布', '白带', '绷带', '头带', '额带')) else ' '
    print(' %s p%-4d 格%-3s %s' % (mark, r['page'], r['panel'], r['desc'][:56]))

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    font = ImageFont.load_default()

CELL = 140
cols = 6
n = len(rows)
rr = (n + cols - 1) // cols
sheet = Image.new('RGB', (CELL * cols, (CELL + 34) * rr), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for i, r in enumerate(rows):
    x = (i % cols) * CELL
    y = (i // cols) * (CELL + 34)
    t = Image.open(r['file']).convert('RGB')
    t.thumbnail((CELL - 6, CELL - 20))
    sheet.paste(t, (x + 3, y + 3))
    d.text((x + 3, y + CELL + 2), 'p%d格%s' % (r['page'], r['panel']),
           fill=(20, 20, 20), font=font)
sheet.save('data/tmp/wuxian_pages_sel.jpg', quality=92)
print('\n-> data/tmp/wuxian_pages_sel.jpg')
