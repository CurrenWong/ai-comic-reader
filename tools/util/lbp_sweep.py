# -*- coding: utf-8 -*-
"""参数扫描：确认是参数问题还是分类器不适配这种画风。"""
import io
import json
import os

import cv2
import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
C = cv2.CascadeClassifier('models/lbpcascade_animeface.xml')

idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
panels = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r['panels']:
        panels['%d_%s' % (int(r['page']), pn.get('id'))] = (r, pn)

r, pn = panels['19_3']
e = idx[int(r['page'])]
W, H = e['size']
im = Image.open(e['file']).convert('RGB')
x, y, w, h = pn['bbox']
panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                 int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
print('格尺寸', panel.size)

for scale in (1, 2, 3):
    big = panel.resize((panel.size[0] * scale, panel.size[1] * scale), Image.LANCZOS)
    gray = cv2.cvtColor(np.array(big), cv2.COLOR_RGB2GRAY)
    for eq in (False, True):
        g = cv2.equalizeHist(gray) if eq else gray
        for mn in (2, 3, 4):
            for sf in (1.03, 1.08, 1.15):
                f = C.detectMultiScale(g, scaleFactor=sf, minNeighbors=mn, minSize=(16, 16))
                if len(f):
                    print('  放大%d eq=%s minN=%d sf=%.2f → %d 张' % (scale, eq, mn, sf, len(f)))
    print('放大%d 完成' % scale)

# 也试整页
full = Image.open(e['file']).convert('RGB')
for scale in (1, 2):
    big = full.resize((full.size[0] * scale, full.size[1] * scale), Image.LANCZOS)
    gray = cv2.cvtColor(np.array(big), cv2.COLOR_RGB2GRAY)
    f = C.detectMultiScale(cv2.equalizeHist(gray), 1.05, 3, minSize=(20, 20))
    print('整页 放大%d → %d 张' % (scale, len(f)))
