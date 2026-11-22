# -*- coding: utf-8 -*-
"""判定 bbox 坐标约定：/1000、big 像素、整页像素。比较重算裁框的纯黑占比。"""
import io
import json
import os
import statistics as st

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}

panels = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r.get('panels', []):
        if 'bbox' not in pn:
            continue
        panels[(int(r['page']), str(pn.get('id')))] = dict(
            pn, page=int(r['page']), file=r['file'])

heads = [json.loads(l) for l in io.open('data/heads.jsonl', encoding='utf-8')]
print('panels %d 个，heads 记录 %d 条' % (len(panels), len(heads)))


def black(im):
    g = im.convert('L').resize((64, 64))
    px = list(g.getdata())
    return 100.0 * sum(1 for v in px if v < 18) / len(px)


rows = []
for rec in heads[:60]:
    pn = panels.get((int(rec['page']), str(rec['panel'])))
    if not pn:
        continue
    im = Image.open(os.path.join(ROOT, pn['file'])).convert('RGB')
    W, H = im.size
    x, y, w, h = pn['bbox']
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    bw, bh = panel.size[0] * 3, panel.size[1] * 3
    big = panel.resize((bw, bh), Image.LANCZOS)

    for hd in rec['heads'][:2]:
        bb = hd['bbox_in_panel']
        sx, sy = bw / W, bh / H
        cands = {
            'A_/1000': (bb[0] / 1000 * bw, bb[1] / 1000 * bh,
                        (bb[0] + bb[2]) / 1000 * bw, (bb[1] + bb[3]) / 1000 * bh),
            'B_bigpx': (bb[0], bb[1], bb[0] + bb[2], bb[1] + bb[3]),
            'C_pagepx': (bb[0] * sx, bb[1] * sy, (bb[0] + bb[2]) * sx, (bb[1] + bb[3]) * sy),
        }
        res = {}
        for nm, (x0, y0, x1, y1) in cands.items():
            x0, y0 = max(0.0, x0), max(0.0, y0)
            x1, y1 = min(float(bw), x1), min(float(bh), y1)
            if x1 - x0 < 8 or y1 - y0 < 8:
                res[nm] = None
                continue
            res[nm] = round(black(big.crop((int(x0), int(y0), int(x1), int(y1)))), 1)
        rows.append((rec['page'], str(rec['panel']), hd.get('file', ''), res))

print('%-5s %-4s %-20s %s' % ('页', '格', '文件', 'A_/1000 | B_bigpx | C_pagepx'))
for r in rows[:10]:
    print('%-5s %-4s %-20s %s' % (r[0], r[1], os.path.basename(r[2]), r[3]))

for nm in ('A_/1000', 'B_bigpx', 'C_pagepx'):
    vals = [r[3][nm] for r in rows if r[3].get(nm) is not None]
    print('%s: 有效 %d/%d，平均纯黑 %.1f%%' % (nm, len(vals), len(rows),
                                            st.mean(vals) if vals else -1))
