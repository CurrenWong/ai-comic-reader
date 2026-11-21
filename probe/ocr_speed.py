# -*- coding: utf-8 -*-
"""吞吐实测：12 页 OCR 计时 + 每页文本行数统计。"""
import os, io, time, zipfile, statistics
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR

PATH = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\89c1ff805ba3097278fbfa9e.epub'
z = zipfile.ZipFile(PATH)
pages = ['images/%05d.jpeg' % i for i in range(200, 212)]

ocr = RapidOCR()
# 预热
_ = ocr(np.array(Image.open(io.BytesIO(z.read(pages[0]))).convert('RGB').resize((1036, 1502))))

times, counts = [], []
for p in pages:
    im = Image.open(io.BytesIO(z.read(p))).convert('RGB')
    w, h = im.size
    big = np.array(im.resize((w * 2, h * 2), Image.LANCZOS))
    t0 = time.time()
    res, _ = ocr(big)
    dt = time.time() - t0
    times.append(dt)
    counts.append(len(res or []))
    print('%-22s %dx%d  %5.2fs  lines=%d' % (p, w, h, dt, len(res or [])))

print('---')
print('per-page mean %.2fs median %.2fs' % (statistics.mean(times), statistics.median(times)))
print('lines mean %.1f median %.0f' % (statistics.mean(counts), statistics.median(counts)))
print('est 1029 pages: %.1f min' % (sum(times) / len(times) * 1029 / 60))
