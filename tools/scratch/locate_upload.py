# -*- coding: utf-8 -*-
"""定位用户上传的四格图来自仓库哪一页（像素级模板匹配 + CLIP 兜底）。"""
import io
import json
import os
import sys

import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
UP = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\f5a0e02e1d98037d8d64e288.png'

im = Image.open(UP).convert('RGB')
W, H = im.size
boxes = {
    'L1': (0, 0, int(W * 0.225), int(H * 0.46)),
    'L2': (int(W * 0.235), 0, int(W * 0.465), int(H * 0.46)),
    'L3': (int(W * 0.475), 0, int(W * 0.725), int(H * 0.46)),
    'L4': (int(W * 0.735), 0, W, int(H * 0.46)),
}
tiles = {k: im.crop(b) for k, b in boxes.items()}

# 1) 像素级：上传格可能就是 chars/heads/ 里的整格图（缩放后）
def sig(img, n=16):
    g = img.convert('L').resize((n, n))
    a = np.asarray(g, dtype=float)
    a = a - a.mean()
    return a / (np.linalg.norm(a) + 1e-9)

tsig = {k: sig(v) for k, v in tiles.items()}

dirs = ['chars/heads', 'chars/temp/heads_v4', 'chars/temp/heads_new', 'chars/temp/heads_pB']
files = []
for d in dirs:
    if not os.path.isdir(d):
        continue
    for f in os.listdir(d):
        if f.endswith('.jpg'):
            files.append(d + '/' + f)
print('候选图库', len(files))

best = []
for f in files:
    try:
        with Image.open(f) as ii:
            s = sig(ii)
    except Exception:
        continue
    sc = {k: float((s * v).mean()) for k, v in tsig.items()}
    k = max(sc, key=sc.get)
    best.append((sc[k], k, f))

best.sort(reverse=True)
print('\n像素级相似度 TOP 15：')
for sc, k, f in best[:15]:
    print('  %.3f  %-6s %s' % (sc, k, f))
