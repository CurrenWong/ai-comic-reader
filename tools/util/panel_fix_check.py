# -*- coding: utf-8 -*-
"""按「页面×3 像素」的正确比例重裁几格，肉眼验证。"""
import io
import json
import os

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
want = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    pg = int(r['page'])
    if pg in (15, 23, 43) and pg not in want:
        want[pg] = r

tiles = []
for pg, r in want.items():
    e = idx[pg]
    W, H = e['size']
    im = Image.open(e['file']).convert('RGB')
    for pn in r['panels'][:3]:
        x, y, w, h = pn['bbox']
        S = 1.0
        box = (int(x / 1000 * W), int(y / 1000 * H),
               int((x + w) / 1000 * W), int((y + h) / 1000 * H))
        c = im.crop(box)
        c.thumbnail((260, 260))
        tiles.append((pg, pn.get('id'), c, box))

cols = len(tiles)
Hh = max(t[2].size[1] for t in tiles)
Wd = sum(t[2].size[0] for t in tiles) + 8 * cols
sheet = Image.new('RGB', (Wd, Hh + 20), (245, 245, 245))
x0 = 0
for pg, pid, c, box in tiles:
    sheet.paste(c, (x0, 20))
    x0 += c.size[0] + 8
    print('p%-4s 格%-3s 裁框 %s 尺寸 %s' % (pg, pid, box, c.size))
sheet.save('data/tmp/panel_fix.jpg', quality=92)
print('-> data/tmp/panel_fix.jpg')
