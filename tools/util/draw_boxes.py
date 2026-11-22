# -*- coding: utf-8 -*-
"""把两种假设的裁框画在整格图上，判断到底哪个对。"""
import io
import json
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
panels = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r.get('panels', []):
        if 'bbox' in pn:
            panels[(int(r['page']), str(pn.get('id')))] = pn

recs = [json.loads(l) for l in io.open('data/heads.jsonl', encoding='utf-8')]

picks = []
for rec in recs:
    if int(rec['page']) not in (15, 16, 23):
        continue
    pn = panels.get((int(rec['page']), str(rec['panel'])))
    e = idx.get(rec['page'])
    if not pn or not e or not rec['heads']:
        continue
    picks.append((rec, pn, e))
    if len(picks) >= 3:
        break

for k, (rec, pn, e) in enumerate(picks, 1):
    im = Image.open(os.path.join(ROOT, e['file'])).convert('RGB')
    W, H = im.size
    x, y, w, h = pn['bbox']
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    bw, bh = panel.size[0] * 2, panel.size[1] * 2
    big = panel.resize((bw, bh), Image.LANCZOS)
    d = ImageDraw.Draw(big)
    hd = rec['heads'][0]
    bb = hd['bbox_in_panel']
    # 红 = /1000，蓝 = 像素
    r0 = (bb[0] / 1000 * bw, bb[1] / 1000 * bh,
          (bb[0] + bb[2]) / 1000 * bw, (bb[1] + bb[3]) / 1000 * bh)
    b0 = (bb[0], bb[1], bb[0] + bb[2], bb[1] + bb[3])
    d.rectangle(r0, outline=(255, 0, 0), width=4)
    d.rectangle(b0, outline=(0, 120, 255), width=4)
    big.thumbnail((760, 760))
    out = 'data/tmp/boxes_%d.jpg' % k
    big.save(out, quality=90)
    print('%s  page=%s panel=%s bbox(page)=%s  big=%dx%d  head_bb=%s  size=%s'
          % (out, rec['page'], rec['panel'], pn['bbox'], bw, bh, bb, hd.get('size')))
