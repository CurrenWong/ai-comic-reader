# -*- coding: utf-8 -*-
"""探针：用模板匹配把"头图裁片"贴回整页的真实位置（试 1/3、1/2、1 缩放）。"""
import io
import json
import os

import cv2
import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
for f, pg in [('chars/temp/heads_v4/0957_6_1.jpg', 957),
              ('chars/temp/heads_v4/0957_9_2.jpg', 957),
              ('chars/temp/heads_v4/0957_4_4.jpg', 957),
              ('chars/temp/heads_v4/0957_3_1.jpg', 957),
              ('chars/temp/heads_v4/0718_9_1.jpg', 718)]:
    page = Image.open(idx[pg]['file']).convert('RGB')
    crop = Image.open(f).convert('RGB')
    W0, H0 = page.size
    pg1 = np.array(page.convert('L'))
    print('%-26s 页面 %dx%d 裁片 %s' % (os.path.basename(f), W0, H0, crop.size))
    for div in (3, 3.0, 2):
        cw, ch = max(8, int(crop.size[0] / div)), max(8, int(crop.size[1] / div))
        if cw >= W0 or ch >= H0:
            continue
        g = np.array(crop.convert('L').resize((cw, ch), Image.LANCZOS))
        r = cv2.matchTemplate(pg1, g, cv2.TM_CCOEFF_NORMED)
        _, mx, _, ml = cv2.minMaxLoc(r)
        print('   div=%s 相似 %.3f → 页面[%.0f,%.0f] 尺寸[%.0f,%.0f]'
              % (div, mx, ml[0] / W0 * 1000, ml[1] / H0 * 1000, cw / W0 * 1000, ch / H0 * 1000))
