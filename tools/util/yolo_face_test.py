# -*- coding: utf-8 -*-
"""yolov8n-face 推理试验：OpenCV DNN，检测漫画格里的人脸。"""
import io
import json
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw

os.chdir(r'D:\Project\AI_comic_reader')

net = cv2.dnn.readNetFromONNX('models/yolov8n-face.onnx')
print('模型载入 OK')

idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
panels = {}
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for pn in r['panels']:
        panels['%d_%s' % (int(r['page']), pn.get('id'))] = (r, pn)

SIZE = 640


def letterbox(im, size=SIZE):
    w, h = im.size
    s = min(size / w, size / h)
    nw, nh = int(w * s), int(h * s)
    canvas = Image.new('RGB', (size, size), (114, 114, 114))
    canvas.paste(im.resize((nw, nh), Image.LANCZOS), ((size - nw) // 2, (size - nh) // 2))
    return canvas, s, (size - nw) // 2, (size - nh) // 2


def detect(pil, conf_thr=0.25):
    canvas, s, px, py = letterbox(pil)
    arr = np.array(canvas)[:, :, ::-1].astype(np.float32) / 255.0
    blob = cv2.dnn.blobFromImage(arr, 1.0, (SIZE, SIZE), swapRB=True)
    net.setInput(blob)
    out = net.forward()
    o = out[0] if out.ndim == 3 else out
    if o.shape[0] < o.shape[1] and o.shape[0] <= 64:      # (4+nc, N)
        o = o.T
    boxes, scores = [], []
    for row in o:
        if len(row) < 5:
            continue
        sc = float(row[4]) if len(row) == 5 else float(max(row[4:5]))
        if sc < conf_thr:
            continue
        cx, cy, w, h = row[:4]
        x0, y0 = (cx - w / 2 - px) / s, (cy - h / 2 - py) / s
        x1, y1 = (cx + w / 2 - px) / s, (cy + h / 2 - py) / s
        boxes.append([x0, y0, x1 - x0, y1 - y0])
        scores.append(sc)
    if not boxes:
        return []
    keep = cv2.dnn.NMSBoxes([[int(b[0]), int(b[1]), int(b[2]), int(b[3])] for b in boxes],
                            scores, conf_thr, 0.45)
    return [boxes[i] for i in np.array(keep).reshape(-1)]


keys = ['15_1', '15_3', '15_4', '19_3', '23_3', '43_4']
CELL = 210
sheet = Image.new('RGB', (CELL * len(keys), CELL), (250, 250, 250))
tot = 0
for i, k in enumerate(keys):
    r, pn = panels[k]
    e = idx[int(r['page'])]
    W, H = e['size']
    im = Image.open(e['file']).convert('RGB')
    x, y, w, h = pn['bbox']
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    big = panel.resize((panel.size[0] * 2, panel.size[1] * 2), Image.LANCZOS)
    dets = detect(big, 0.25)
    tot += len(dets)
    vis = big.copy().resize((CELL, CELL))
    sx, sy = CELL / big.size[0], CELL / big.size[1]
    d = ImageDraw.Draw(vis)
    for (bx, by, bw, bh) in dets:
        d.rectangle([bx * sx, by * sy, (bx + bw) * sx, (by + bh) * sy],
                    outline=(255, 0, 0), width=2)
    sheet.paste(vis, (i * CELL, 0))
    print('%s：格 %dx%d → 检出 %d 张脸' % (k, panel.size[0], panel.size[1], len(dets)))

sheet.save('data/tmp/yolo_face.jpg', quality=92)
print('合计 %d 张脸 -> data/tmp/yolo_face.jpg' % tot)
