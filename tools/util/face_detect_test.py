# -*- coding: utf-8 -*-
"""离线人头检测试验：lbpcascade_animeface 在格子图上找脸，外扩成「头」。"""
import io
import json
import os

import cv2
import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

CASCADE = cv2.CascadeClassifier('models/lbpcascade_animeface.xml')
idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}

panels = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r['panels']:
        panels['%d_%s' % (int(r['page']), pn.get('id'))] = (r, pn)

keys = ['15_1', '15_4', '19_3', '23_3', '43_4', '43_2']
rows = []
for k in keys:
    if k not in panels:
        continue
    r, pn = panels[k]
    e = idx[int(r['page'])]
    W, H = e['size']
    im = Image.open(e['file']).convert('RGB')
    x, y, w, h = pn['bbox']
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    scale = 3
    big = panel.resize((panel.size[0] * scale, panel.size[1] * scale), Image.LANCZOS)
    arr = np.array(big)
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    gray = cv2.equalizeHist(gray)
    faces = CASCADE.detectMultiScale(gray, scaleFactor=1.08, minNeighbors=4,
                                     minSize=(24, 24))
    rows.append((k, big, faces))
    print('%s：格 %dx%d（放大后 %dx%d），检测到 %d 张脸'
          % (k, panel.size[0], panel.size[1], big.size[0], big.size[1], len(faces)))

# 拼图：每格画框 + 把人头裁出来排一排
CELL = 200
sheet = Image.new('RGB', (CELL * len(rows), CELL * 2), (250, 250, 250))
for i, (k, big, faces) in enumerate(rows):
    vis = big.copy().resize((CELL, CELL))
    sx, sy = CELL / big.size[0], CELL / big.size[1]
    d = None
    from PIL import ImageDraw
    d = ImageDraw.Draw(vis)
    for (fx, fy, fw, fh) in faces:
        # 外扩到「含头发的头」
        cx, cy = fx + fw / 2, fy + fh / 2
        hw, hh = fw * 0.95, fh * 1.15
        box = [cx - hw / 2, cy - hh * 0.62, cx + hw / 2, cy + hh * 0.38]
        d.rectangle([box[0] * sx, box[1] * sy, box[2] * sx, box[3] * sy],
                    outline=(255, 0, 0), width=2)
    sheet.paste(vis, (i * CELL, 0))
sheet.save('data/tmp/face_detect.jpg', quality=92)
print('-> data/tmp/face_detect.jpg')
