# -*- coding: utf-8 -*-
"""参数扫描：放大倍数 × 置信度阈值，看能救回多少小头。"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import head_yolo_test as base  # 复用 detect/panels

import numpy as np
from PIL import Image

keys = ['15_1', '15_3', '15_4', '19_3', '23_3', '43_4']
print('%-22s %s' % ('配置', ' '.join('%6s' % k for k in keys) + '   合计'))
for scale in (2, 4):
    for conf in (0.383, 0.25, 0.15):
        counts = []
        for k in keys:
            r, pn = base.panels[k]
            e = base.idx[int(r['page'])]
            W, H = e['size']
            im = Image.open(e['file']).convert('RGB')
            x, y, w, h = pn['bbox']
            panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                             int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
            big = panel.resize((panel.size[0] * scale, panel.size[1] * scale), Image.LANCZOS)
            dets = base.detect(big, conf)
            counts.append(len(dets))
        print('放大%d× conf=%.3f     %s   %5d'
              % (scale, conf, ' '.join('%6d' % c for c in counts), sum(counts)))
