# -*- coding: utf-8 -*-
"""给 heads_yolo_verify 加分块检测：640 窗口带 20% 重叠，避免小头被缩没。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\heads_yolo_verify.py'
s = io.open(P, encoding='utf-8').read()

if 'def detect_tiled' not in s:
    add = '''

def detect_tiled(big, conf, win=640, overlap=0.2):
    """把大图切 640 窗口逐个检测，坐标合回原图。"""
    W, H = big.size
    if W <= win and H <= win:
        return detect(big, conf)
    stride = int(win * (1 - overlap))
    boxes, scores = [], []
    ys = list(range(0, max(1, H - win), stride)) + [max(0, H - win)]
    xs = list(range(0, max(1, W - win), stride)) + [max(0, W - win)]
    for oy in sorted(set(ys)):
        for ox in sorted(set(xs)):
            tile = big.crop((ox, oy, min(W, ox + win), min(H, oy + win)))
            tb, ts = detect(tile, conf)
            for (x, y, w, h), sc in zip(tb, ts):
                boxes.append([x + ox, y + oy, w, h])
                scores.append(sc)
    if not boxes:
        return [], []
    import numpy as _np
    order = _np.argsort(scores)[::-1]
    keep = []
    for i in order:
        if all(iou(boxes[i], boxes[j]) < 0.45 for j in keep):
            keep.append(i)
    return [boxes[i] for i in keep], [scores[i] for i in keep]
'''
    s = s.replace("\ndef filter_boxes(", add + "\n\ndef filter_boxes(")
    s = s.replace("    boxes, scores = detect(big, conf)",
                  "    boxes, scores = detect_tiled(big, conf)")
    io.open(P, 'w', encoding='utf-8').write(s)

import ast
ast.parse(io.open(P, encoding='utf-8').read())
print('已加入分块检测')
