# -*- coding: utf-8 -*-
"""动漫头部检测 v2.0_s_yv11 在漫画格上的实测（onnxruntime，无 torch）。"""
import io
import json
import os

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw

os.chdir(r'D:\Project\AI_comic_reader')

sess = ort.InferenceSession('models/head_v20s_model.onnx',
                            providers=['CPUExecutionProvider'])
inp = sess.get_inputs()[0]
print('输入', inp.name, inp.shape, inp.type)
outs = sess.get_outputs()
for o in outs:
    print('输出', o.name, o.shape)

SIZE = 640
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def preprocess(pil):
    w, h = pil.size
    s = min(SIZE / w, SIZE / h)
    nw, nh = int(w * s), int(h * s)
    canvas = Image.new('RGB', (SIZE, SIZE), (114, 114, 114))
    canvas.paste(pil.resize((nw, nh), Image.LANCZOS), ((SIZE - nw) // 2, (SIZE - nh) // 2))
    arr = np.array(canvas, np.float32) / 255.0
    arr = (arr - MEAN) / STD
    arr = arr.transpose(2, 0, 1)[None]
    return arr, s, (SIZE - nw) // 2, (SIZE - nh) // 2


def iou(a, b):
    x0 = max(a[0], b[0]); y0 = max(a[1], b[1])
    x1 = min(a[0] + a[2], b[0] + b[2]); y1 = min(a[1] + a[3], b[1] + b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    ua = a[2] * a[3] + b[2] * b[3] - inter
    return inter / ua if ua > 0 else 0


def detect(pil, conf=0.383):
    arr, s, px, py = preprocess(pil)
    out = sess.run(None, {inp.name: arr})[0]
    o = out[0]
    if o.shape[0] < o.shape[1]:
        o = o.T                              # (N, 5)
    boxes, scores = [], []
    for row in o:
        sc = float(row[4]) if o.shape[1] == 5 else float(row[4])
        if sc < conf:
            continue
        cx, cy, w, h = [float(v) for v in row[:4]]
        x0, y0 = (cx - w / 2 - px) / s, (cy - h / 2 - py) / s
        x1, y1 = (cx + w / 2 - px) / s, (cy + h / 2 - py) / s
        boxes.append([x0, y0, x1 - x0, y1 - y0])
        scores.append(sc)
    order = np.argsort(scores)[::-1]
    keep = []
    for i in order:
        if all(iou(boxes[i], boxes[j]) < 0.5 for j in keep):
            keep.append(i)
    return [boxes[i] for i in keep]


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
    r, pn = panels[k]
    e = idx[int(r['page'])]
    W, H = e['size']
    im = Image.open(e['file']).convert('RGB')
    x, y, w, h = pn['bbox']
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    big = panel.resize((panel.size[0] * 2, panel.size[1] * 2), Image.LANCZOS)
    dets = detect(big)
    tot += len(dets)
    vis = big.copy().resize((CELL, CELL))
    sx, sy = CELL / big.size[0], CELL / big.size[1]
    d = ImageDraw.Draw(vis)
    for (bx, by, bw, bh) in dets:
        d.rectangle([bx * sx, by * sy, (bx + bw) * sx, (by + bh) * sy],
                    outline=(0, 200, 0), width=2)
    sheet.paste(vis, (i * CELL, 0))
    print('%s：%dx%d → %d 个头' % (k, panel.size[0], panel.size[1], len(dets)))

sheet.save('data/tmp/head_yolo.jpg', quality=92)
print('合计 %d 个头 -> data/tmp/head_yolo.jpg' % tot)
