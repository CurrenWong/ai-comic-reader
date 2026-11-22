# -*- coding: utf-8 -*-
"""把 p227/p228/p230 上的无限写入 names_k，并用它们反查更多。"""
import io
import json
import math
import os
import re
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

# 1) 取这三页的无限
PAGES = {227, 228, 230}
heads = []
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    if int(r['page']) not in PAGES:
        continue
    for h in r['heads']:
        heads.append({'page': int(r['page']), 'panel': r['panel'],
                      'file': h['file'], 'desc': h.get('desc') or ''})

sel = [h for h in heads
       if ('深蓝' in h['desc'] or '蓝色' in h['desc'])
       and any(k in h['desc'] for k in ('白布', '白带', '绷带', '头带', '额带'))]
print('三页上判为无限：')
for h in sel:
    print('  p%-4d %s' % (h['page'], h['desc'][:46]))

names = json.load(open('data/names_k.json', encoding='utf-8'))
names['无限'] = {'clusters': [], 'files': [h['file'] for h in sel], 'exclude': []}
json.dump(names, open('data/names_k.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n已写入 data/names_k.json：无限 = %d 张' % len(sel))

# 2) 反查
it_all = []
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        if os.path.exists(h['file']):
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


refs_t = [tv(tf(h['desc'])) for h in sel]
refs_c = [cf(h['file']) for h in sel]

scored = []
sel_files = {h['file'] for h in sel}
for it, t in zip(it_all, ts):
    if it['file'] in sel_files:
        continue
    v = tv(t)
    c = cf(it['file'])
    s = max(0.55 * cos(v, rt) + 0.45 * float(np.dot(c, rc))
            for rt, rc in zip(refs_t, refs_c))
    if '大圆' in it['desc'] or '圆环' in it['desc']:
        s -= 0.08
    scored.append((s, it))
scored.sort(key=lambda x: -x[0])

print('\n无限相似 Top 16：')
for s, it in scored[:16]:
    print('  %.2f  p%-4d  %s' % (s, it['page'], it['desc'][:50]))

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    font = ImageFont.load_default()

CELL = 125
top = scored[:20]
cols = 7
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
sheet.save('data/tmp/wuxian_more.jpg', quality=92)
print('\n-> data/tmp/wuxian_more.jpg（编号 1-20，可报编号）')
