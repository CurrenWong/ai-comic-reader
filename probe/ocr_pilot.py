# -*- coding: utf-8 -*-
"""OCR 可行性实测：3 页样本，2x 放大后跑 rapidocr。"""
import os, json
from PIL import Image
import numpy as np
from rapidocr_onnxruntime import RapidOCR

HERE = os.path.dirname(os.path.abspath(__file__))
ocr = RapidOCR()

for fn in ['sample_p5_0.jpg', 'sample_p5_2.jpg', 'sample_big_2.jpg']:
    p = os.path.join(HERE, fn)
    if not os.path.exists(p):
        print('skip', fn)
        continue
    im = Image.open(p).convert('RGB')
    w, h = im.size
    big = im.resize((w * 2, h * 2), Image.LANCZOS)
    res, _ = ocr(np.array(big))
    print('===', fn, im.size, '-> boxes', len(res or []))
    rows = []
    for box, txt, conf in (res or []):
        ys = [pt[1] for pt in box]
        xs = [pt[0] for pt in box]
        rows.append((min(ys), min(xs), txt, conf))
    rows.sort()
    for y, x, txt, conf in rows:
        print('  y=%4d x=%4d %.3f  %s' % (y / 2, x / 2, conf, txt))
