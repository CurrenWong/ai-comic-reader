# -*- coding: utf-8 -*-
"""YuNet 在漫画格上的检测试验（离线，无 API）。"""
import io
import json
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw

os.chdir(r'D:\Project\AI_comic_reader')

det = cv2.FaceDetectorYN.create('models/yunet.onnx', '', (320, 320), 0.6, 0.3, 5000)
idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
panels = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r['panels']:
        panels['%d_%s' % (int(r['page']), pn.get('id'))] = (r, pn)

keys = ['15_1', '15_4', '19_3', '23_3', '43_4', '43_2']
CELL = 200
sheet = Image.new('RGB', (CELL * len(keys), CELL), (250, 250, 250))
total = 0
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
    big = panel.resize((panel.size[0] * 2, panel.size[1] * 2), Image.LANCZOS)
    arr = np.array(big)[:, :, ::-1].copy()
    det.setInputSize((arr.shape[1], arr.shape[0]))
    _, faces = det.detect(arr)
    n = 0 if faces is None else len(faces)
    total += n
    vis = big.copy().resize((CELL, CELL))
    sx, sy = CELL / big.size[0], CELL / big.size[1]
    d = ImageDraw.Draw(vis)
    if faces is not None:
        for f in faces:
            fx, fy, fw, fh = f[:4]
            d.rectangle([fx * sx, fy * sy, (fx + fw) * sx, (fy + fh) * sy],
                        outline=(255, 0, 0), width=2)
    sheet.paste(vis, (i * CELL, 0))
    print('%s 检测 %d 张脸' % (k, n))
sheet.save('data/tmp/yunet.jpg', quality=92)
print('合计 %d 张脸 -> data/tmp/yunet.jpg' % total)
