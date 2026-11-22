# -*- coding: utf-8 -*-
"""YOLO(conf 0.15, 4×) vs VLM v3：同样 6 格的检出数量与可视对比。"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import head_yolo_test as base

import numpy as np
from PIL import Image, ImageDraw, ImageFont

keys = ['15_1', '15_3', '15_4', '19_3', '23_3', '43_4']
v3 = {json.loads(l)['key']: json.loads(l) for l in io.open('data/tmp/heads_v3.jsonl', encoding='utf-8')}

font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
CW, CH, LEFT = 250, 250, 0
sheet = Image.new('RGB', (CW * len(keys), CH + 30), (255, 255, 255))
d0 = ImageDraw.Draw(sheet)
tot_y = tot_v = 0
for i, k in enumerate(keys):
    r, pn = base.panels[k]
    e = base.idx[int(r['page'])]
    W, H = e['size']
    im = Image.open(e['file']).convert('RGB')
    x, y, w, h = pn['bbox']
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    big = panel.resize((panel.size[0] * 4, panel.size[1] * 4), Image.LANCZOS)
    dets = base.detect(big, 0.15)
    nv = len(v3.get(k, {}).get('heads', []))
    tot_y += len(dets)
    tot_v += nv
    vis = big.resize((CW, CH))
    sx, sy = CW / big.size[0], CH / big.size[1]
    dd = ImageDraw.Draw(vis)
    for (bx, by, bw, bh) in dets:
        dd.rectangle([bx * sx, by * sy, (bx + bw) * sx, (by + bh) * sy],
                     outline=(0, 200, 0), width=2)
    sheet.paste(vis, (i * CW, 26))
    d0.text((i * CW + 4, 4), '%s  YOLO %d / VLM %d' % (k, len(dets), nv),
            fill=(30, 30, 30), font=font)

sheet.save('data/tmp/yolo_vs_vlm.jpg', quality=92)
print('-> data/tmp/yolo_vs_vlm.jpg')
print('合计：YOLO %d 个 / VLM(v3) %d 个' % (tot_y, tot_v))
