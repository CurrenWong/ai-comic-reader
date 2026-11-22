# -*- coding: utf-8 -*-
"""用 lbpcascade_animeface 实测：6 个格的检出情况（离线，0 成本）。"""
import io
import json
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw

os.chdir(r'D:\Project\AI_comic_reader')

CASCADE = cv2.CascadeClassifier('models/lbpcascade_animeface.xml')
print('分类器加载：', not CASCADE.empty())

idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
panels = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r['panels']:
        panels['%d_%s' % (int(r['page']), pn.get('id'))] = (r, pn)

keys = ['15_1', '15_3', '15_4', '19_3', '23_3', '43_4']
CELL = 210
sheet = Image.new('RGB', (CELL * len(keys), CELL), (250, 250, 250))
tot = 0
for i, k in enumerate(keys):
    if k not in panels:
        continue
    r, pn = panels[k]
    e = idx[int(r['page'])]
    W, H = e['size']
    im = Image.open(e['file']).convert('RGB')
    x, y, w, h = pn['bbox']
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    scale = 2
    big = panel.resize((panel.size[0] * scale, panel.size[1] * scale), Image.LANCZOS)
    gray = cv2.cvtColor(np.array(big), cv2.COLOR_RGB2GRAY)
    gray = cv2.equalizeHist(gray)
    faces = CASCADE.detectMultiScale(gray, scaleFactor=1.08, minNeighbors=4, minSize=(20, 20))
    tot += len(faces)
    vis = big.copy().resize((CELL, CELL))
    sx, sy = CELL / big.size[0], CELL / big.size[1]
    d = ImageDraw.Draw(vis)
    for (fx, fy, fw, fh) in faces:
        d.rectangle([fx * sx, fy * sy, (fx + fw) * sx, (fy + fh) * sy],
                    outline=(255, 0, 0), width=2)
    sheet.paste(vis, (i * CELL, 0))
    print('%s 检出 %d 张脸（格 %dx%d）' % (k, len(faces), panel.size[0], panel.size[1]))

sheet.save('data/tmp/lbp_test.jpg', quality=92)
print('合计 %d 张脸 -> data/tmp/lbp_test.jpg' % tot)
