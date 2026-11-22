# -*- coding: utf-8 -*-
"""以「种子头」全库找相似（文本描述 + 颜色），输出 top 24 供确认。"""
import io
import json
import math
import os
import re
import sys
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

SEED = sys.argv[1] if len(sys.argv) > 1 else None

it_all = []
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        if os.path.exists(h['file']):
            it_all.append({'page': int(r['page']), 'file': h['file'],
                           'desc': h.get('desc') or ''})

if not SEED:
    cand = [it for it in it_all if '高束髻' in it['desc'] and '红边' in it['desc']]
    SEED = cand[0]['file'] if cand else it_all[0]['file']
seed = next(it for it in it_all if it['file'] == SEED)
print('种子：', os.path.basename(SEED), '|', seed['desc'], '| p%d' % seed['page'])

KW = ['黑', '棕', '褐', '金', '银', '白', '灰', '蓝', '绿', '红', '紫', '粉',
      '短发', '长发', '卷发', '马尾', '髻', '束髻', '刘海', '光头', '尖耳',
      '耳环', '耳饰', '红绳', '颈圈', '项链', '绷带', '发带', '头带', '胡须',
      '铠甲', '长袍', '黑衣', '红边', '立领', '白内衫', '蓝外袍']


def tf(s):
    v = Counter()
    for k in KW:
        if k in s:
            v['k:' + k] += 1.0
    for i in range(len(s) - 1):
        g = s[i:i + 2]
        if not re.search(r'[，。、；：！？\s]', g):
            v['g:' + g] += 0.3
    return v


def cf(path):
    im = Image.open(path).convert('RGB')
    a = np.array(im)
    hsv = np.array(im.convert('HSV'))
    m = a.sum(axis=2) > 60
    h, s_, v_ = hsv[..., 0][m], hsv[..., 1][m], hsv[..., 2][m]
    if len(h) < 40:
        m = np.ones(a.shape[:2], bool)
        h, s_, v_ = hsv[..., 0][m], hsv[..., 1][m], hsv[..., 2][m]
    return np.concatenate([
        np.histogram(h, bins=10, range=(0, 255))[0] / max(1, len(h)),
        np.histogram(s_, bins=3, range=(0, 255))[0] / max(1, len(s_)),
        np.histogram(v_, bins=3, range=(0, 255))[0] / max(1, len(v_))])


df = Counter()
ts = [tf(it['desc']) for it in it_all]
for t in ts:
    for k in t:
        df[k] += 1
N = len(ts)


def tv(t):
    p = {k: x * (math.log(N / (1 + df[k])) + 1) for k, x in t.items()}
    n = math.sqrt(sum(v * v for v in p.values())) or 1.0
    return {k: v / n for k, v in p.items()}


def cos(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(k, 0.0) for k, x in a.items())


s_tv = tv(tf(seed['desc']))
s_cv = cf(SEED)
s_cv = s_cv / (np.linalg.norm(s_cv) or 1)

scored = []
for it, t in zip(it_all, ts):
    if it['file'] == SEED:
        continue
    a = 0.7 * cos(s_tv, tv(t)) + 0.3 * float(np.dot(s_cv, cf(it['file']) /
                                                  (np.linalg.norm(cf(it['file'])) or 1)))
    scored.append((a, it))
scored.sort(key=lambda x: -x[0])

print('\nTop 20：')
for a, it in scored[:20]:
    print('  %.2f  p%-4d  %s' % (a, it['page'], it['desc'][:48]))

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    font = ImageFont.load_default()

CELL = 120
top = scored[:24]
cols = 8
rows = (len(top) + cols - 1) // cols
sheet = Image.new('RGB', (CELL * cols, (CELL + 30) * rows), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for i, (a, it) in enumerate(top):
    x = (i % cols) * CELL
    y = (i // cols) * (CELL + 30)
    t = Image.open(it['file']).convert('RGB')
    t.thumbnail((CELL - 6, CELL - 14))
    sheet.paste(t, (x + 3, y + 3))
    d.text((x + 3, y + CELL - 10), 'p%d %.2f' % (it['page'], a), fill=(20, 20, 20), font=font)
sheet.save('data/tmp/seed_match.jpg', quality=92)
print('\n-> data/tmp/seed_match.jpg')
