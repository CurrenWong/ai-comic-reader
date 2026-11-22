# -*- coding: utf-8 -*-
"""无限第二轮扩查：以已确认的 5 张为种子，在全书 3387 头里找同类。"""
import io
import json
import math
import os
import re
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

names = json.load(open('data/names_k.json', encoding='utf-8'))
seeds = names['无限']['files']
print('种子 %d 张：%s' % (len(seeds), [os.path.basename(f) for f in seeds]))

it_all = []
seen = set()
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        if h['file'] in seen or not os.path.exists(h['file']):
            continue
        seen.add(h['file'])
        it_all.append({'page': int(r['page']), 'file': h['file'],
                       'desc': h.get('desc') or ''})

KW = ['黑', '棕', '金', '银', '白', '灰', '蓝', '绿', '红', '紫',
      '短发', '长发', '卷发', '马尾', '髻', '刘海', '光头', '尖耳',
      '耳环', '耳坠', '水滴', '红绳', '绷带', '白布', '发带', '头带',
      '胡须', '黑衣', '红边', '立领', '大圆']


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


def cf(p):
    im = Image.open(p).convert('RGB')
    a = np.array(im)
    hsv = np.array(im.convert('HSV'))
    m = a.sum(axis=2) > 60
    h, s_, v_ = hsv[..., 0][m], hsv[..., 1][m], hsv[..., 2][m]
    if len(h) < 40:
        m = np.ones(a.shape[:2], bool)
        h, s_, v_ = hsv[..., 0][m], hsv[..., 1][m], hsv[..., 2][m]
    f = np.concatenate([
        np.histogram(h, bins=10, range=(0, 255))[0] / max(1, len(h)),
        np.histogram(s_, bins=3, range=(0, 255))[0] / max(1, len(s_)),
        np.histogram(v_, bins=3, range=(0, 255))[0] / max(1, len(v_))])
    return f / (np.linalg.norm(f) or 1)


ts = [tf(it['desc']) for it in it_all]
df = Counter()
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


refs_t, refs_c = [], []
for f in seeds:
    d = next((it['desc'] for it in it_all if it['file'] == f), '')
    refs_t.append(tv(tf(d)))
    refs_c.append(cf(f))

scored = []
for it, t in zip(it_all, ts):
    if it['file'] in set(seeds):
        continue
    v = tv(t)
    c = cf(it['file'])
    s = max(0.55 * cos(v, rt) + 0.45 * float(np.dot(c, rc))
            for rt, rc in zip(refs_t, refs_c))
    if '大圆' in it['desc'] or '圆环' in it['desc']:
        s -= 0.10          # 老君的大圆环，排除
    if '胡须' in it['desc'] or '皱纹' in it['desc']:
        s -= 0.06
    scored.append((s, it))
scored.sort(key=lambda x: -x[0])

print('\nTop 20（编号即图上序号）：')
for i, (s, it) in enumerate(scored[:20], 1):
    print('  %2d  %.2f  p%-4d  %s' % (i, s, it['page'], it['desc'][:46]))

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    font = ImageFont.load_default()

CELL = 125
top = scored[:20]
cols = 5
rows = (len(top) + cols - 1) // cols
sheet = Image.new('RGB', (CELL * cols, (CELL + 30) * rows), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for i, (s, it) in enumerate(top):
    x = (i % cols) * CELL
    y = (i // cols) * (CELL + 30)
    t = Image.open(it['file']).convert('RGB')
    t.thumbnail((CELL - 6, CELL - 14))
    sheet.paste(t, (x + 3, y + 3))
    d.text((x + 3, y + CELL - 10), '%d p%d %.2f' % (i + 1, it['page'], s),
           fill=(20, 20, 20), font=font)
sheet.save('data/tmp/wuxian_round2.jpg', quality=92)
print('\n-> data/tmp/wuxian_round2.jpg')
