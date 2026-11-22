# -*- coding: utf-8 -*-
"""从已知「无限」页面反查：这些页上的头长什么样、落在哪个簇。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

WX_PAGES = [23, 196, 219, 223, 225, 226, 227, 228, 519, 798]
cl_of = {}
for cid, c in ((c['id'], c) for c in json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))):
    for f in c['files']:
        cl_of[f] = cid

rows = []
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    if int(r['page']) not in WX_PAGES:
        continue
    for h in r['heads']:
        rows.append((int(r['page']), r['panel'], h['file'], h.get('desc') or '',
                     cl_of.get(h['file'], '-')))

print('无限已知页上有 %d 个头：' % len(rows))
for p, pn, f, d, cid in rows:
    print('  p%-4d 格%-3s %-6s %s' % (p, pn, cid, d[:52]))

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception:
    font = ImageFont.load_default()

CELL = 150
n = len(rows)
cols = min(8, max(1, n))
rows_n = (n + cols - 1) // cols
sheet = Image.new('RGB', (CELL * cols, (CELL + 22) * rows_n), (255, 255, 255))
d0 = ImageDraw.Draw(sheet)
for i, (p, pn, f, d, cid) in enumerate(rows):
    if not os.path.exists(f):
        continue
    t = Image.open(f).convert('RGB')
    t.thumbnail((CELL - 8, CELL - 26))
    x = (i % cols) * CELL
    y = (i // cols) * (CELL + 22)
    sheet.paste(t, (x + 4, y + 4))
    d0.text((x + 4, y + CELL - 18), 'p%d %s' % (p, cid), fill=(20, 20, 20), font=font)
sheet.save('data/tmp/wuxian_pages.jpg', quality=92)
print('\n-> data/tmp/wuxian_pages.jpg')
