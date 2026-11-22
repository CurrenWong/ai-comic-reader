# -*- coding: utf-8 -*-
"""验证头框格式：[x,y,w,h] vs [x0,y0,x1,y1]，看哪种裁出来像头。"""
import io
import json
import os

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
panels = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r['panels']:
        panels['%d_%s' % (int(r['page']), pn.get('id'))] = (r, pn)

recs = [json.loads(l) for l in io.open('data/tmp/heads_v2.jsonl', encoding='utf-8')]
picks = []
for r in recs:
    if len(r['heads']) >= 2:
        picks.append(r)
    if len(picks) >= 3:
        break

rows = []
for r in picks:
    key = r['key']
    row, pn = panels[key]
    e = idx[int(row['page'])]
    W, H = e['size']
    im = Image.open(e['file']).convert('RGB')
    x, y, w, h = pn['bbox']
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    bw, bh = panel.size[0] * 3, panel.size[1] * 3
    big = panel.resize((bw, bh), Image.LANCZOS)
    for hd in r['heads'][:3]:
        x0, y0, x1, y1 = hd['bbox_in_panel'][:4]
        # A：x,y,w,h
        a = big.crop((int(x0 / 1000 * bw), int(y0 / 1000 * bh),
                      int((x0 + x1) / 1000 * bw), int((y0 + y1) / 1000 * bh)))
        # B：x0,y0,x1,y1
        b = big.crop((int(min(x0, x1) / 1000 * bw), int(min(y0, y1) / 1000 * bh),
                      int(max(x0, x1) / 1000 * bw), int(max(y0, y1) / 1000 * bh)))
        rows.append((key, a, b))

CW, CH = 150, 200
sheet = Image.new('RGB', (CW * 3, CH * 2 * len(rows)), (250, 250, 250))
for i, (k, a, b) in enumerate(rows):
    for j, im in enumerate((a, b)):
        im = im.copy()
        im.thumbnail((CW - 8, CH - 8))
        sheet.paste(im, (j * CW + 4, i * CH * 2 + 4))
        sheet.paste(im, (j * CW + 4, i * CH * 2 + CH + 4)) if False else None
# 简化：左列 A，右列 B，按行排列
sheet = Image.new('RGB', (CW * 3, CH * len(rows)), (250, 250, 250))
y = 0
for k, a, b in rows:
    for j, im in enumerate((a, b)):
        im = im.copy()
        im.thumbnail((CW - 8, CH - 8))
        sheet.paste(im, (j * CW + 4, y + 4))
    y += CH
sheet.save('data/tmp/head_fmt.jpg', quality=92)
print('-> data/tmp/head_fmt.jpg  左列=按 [x,y,w,h]，右列=按 [x0,y0,x1,y1]')
