# -*- coding: utf-8 -*-
"""p0957 页底带：把 conf 降到 0.10，看 p10（中心 873,819）附近到底有没有头候选。"""
import io
import json
import os
import sys

os.chdir(r'D:\Project\AI_comic_reader')
sys.path.insert(0, os.path.join(os.getcwd(), 'tools', 'pipeline'))
from PIL import Image  # noqa: E402
import step06_heads as S  # noqa: E402

PG, BAND = 957, (736, 1000)
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
im = Image.open(idx[PG]['file']).convert('RGB')
W, H = im.size
crop = im.crop((0, int(BAND[0] / 1000 * H), W, int(BAND[1] / 1000 * H)))
big = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
bw, bh = big.size
P10 = (873, 819.5)          # p10 的页面中心
for conf in (0.25, 0.15, 0.10, 0.05):
    boxes, scores = S.detect_tiled(big, conf)
    print('conf=%.2f → 原始候选 %d 个' % (conf, len(boxes)))
    for (a, b, c, d), sc in sorted(zip(boxes, scores), key=lambda t: -t[1])[:8]:
        gx = (a + c / 2) / bw * 1000
        gy = BAND[0] + (b + d / 2) / bh * (BAND[1] - BAND[0])
        dist = ((gx - P10[0]) ** 2 + (gy - P10[1]) ** 2) ** 0.5
        ok = S.filter_boxes([(a, b, c, d)], [sc], bw, bh)
        print('   [%4d,%4d,%4d,%4d] sc=%.2f 页面中心(%.0f,%.0f) 距 p10 %.0f ｜ 过滤后 %s'
              % (a, b, c, d, sc, gx, gy, dist, '保留' if ok else '丢弃'))
