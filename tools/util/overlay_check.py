# -*- coding: utf-8 -*-
"""把格框（绿）与气泡框（红）画在页面上，检查对齐。"""
import io
import json
import os

from PIL import Image, ImageDraw

os.chdir(r'D:\Project\AI_comic_reader')
idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}

want = (19, 43, 15)
recs = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    if int(r['page']) in want:
        recs[int(r['page'])] = r

outs = []
for pg in want:
    r = recs.get(pg)
    if not r:
        continue
    e = idx[pg]
    W, H = e['size']
    im = Image.open(e['file']).convert('RGB')
    d = ImageDraw.Draw(im)
    for pn in r['panels']:
        x, y, w, h = pn['bbox']
        d.rectangle([x / 1000 * W, y / 1000 * H, (x + w) / 1000 * W, (y + h) / 1000 * H],
                    outline=(0, 180, 0), width=2)
        for b in pn.get('bubbles', []):
            x0, y0, x1, y1 = b['box']
            d.rectangle([x0 / 1000 * W, y0 / 1000 * H, x1 / 1000 * W, y1 / 1000 * H],
                        outline=(220, 0, 0), width=1)
    n_in = sum(len(pn.get('bubbles', [])) for pn in r['panels'])
    print('p%-4d 格 %d，挂格气泡 %d，未挂 %d' % (pg, len(r['panels']), n_in,
                                            len(r.get('orphan_bubbles', []))))
    outs.append(im)

if outs:
    wsum = sum(i.size[0] for i in outs) + 10 * (len(outs) - 1)
    hmax = max(i.size[1] for i in outs)
    sheet = Image.new('RGB', (wsum, hmax), 'white')
    x = 0
    for i in outs:
        sheet.paste(i, (x, 0))
        x += i.size[0] + 10
    sheet.save('data/tmp/overlay.jpg', quality=92)
    print('-> data/tmp/overlay.jpg', sheet.size)
