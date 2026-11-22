# -*- coding: utf-8 -*-
"""用历史标注的「无限」图反推新头库：颜色 + 描述双重相似，输出候选。"""
import io
import json
import math
import os
import re
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

# —— 历史标注 ——
label_files, label_descs, label_pages = [], [], set()
d1 = json.load(open('data/named_无限.json', encoding='utf-8'))
for f in d1.get('seeds', []):
    if os.path.exists(f):
        label_files.append(f)
for h in d1.get('hits', []):
    if os.path.exists(h['file']):
        label_files.append(h['file'])
    label_pages.add(int(h['page']))
label_pages |= {int(p) for p in d1.get('pages', [])}

d2 = json.load(open('data/rule_无限.json', encoding='utf-8'))
for h in d2.get('hits', []):
    if os.path.exists(h['file']):
        label_files.append(h['file'])
        if h.get('desc'):
            label_descs.append(h['desc'])
    if h.get('page'):
        label_pages.add(int(h['page']))

label_files = list(dict.fromkeys(label_files))
print('标注图 %d 张，标注描述 %d 条，标注页 %d 个：%s'
      % (len(label_files), len(label_descs), len(label_pages), sorted(label_pages)))

# —— 新库 ——
it_all = []
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        if os.path.exists(h['file']):
            it_all.append({'page': int(r['page']), 'file': h['file'],
                           'desc': h.get('desc') or ''})
print('新库 %d 头' % len(it_all))

KW = ['黑', '棕', '褐', '金', '银', '白', '灰', '蓝', '绿', '红', '紫', '粉',
      '短发', '长发', '卷发', '马尾', '髻', '刘海', '光头', '尖耳',
      '耳环', '耳坠', '耳饰', '水滴', '红绳', '颈圈', '项链', '绷带', '白布',
      '发带', '头带', '胡须', '铠甲', '长袍', '黑衣', '红边', '立领', '大圆']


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
    f = np.concatenate([
        np.histogram(h, bins=10, range=(0, 255))[0] / max(1, len(h)),
        np.histogram(s_, bins=3, range=(0, 255))[0] / max(1, len(s_)),
        np.histogram(v_, bins=3, range=(0, 255))[0] / max(1, len(v_))])
    return f / (np.linalg.norm(f) or 1)


# 标注的颜色中心 & 文本
ref_c = np.mean([cf(f) for f in label_files], axis=0)
ref_c = ref_c / (np.linalg.norm(ref_c) or 1)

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


ref_t = [tv(tf(d)) for d in label_descs] or [tv(tf('深蓝色，水滴形耳环，长发'))]

scored = []
for it, t in zip(it_all, ts):
    v = tv(t)
    ts_sim = max(cos(v, rt) for rt in ref_t)
    c_sim = float(np.dot(ref_c, cf(it['file'])))
    s = 0.55 * ts_sim + 0.45 * c_sim
    if it['page'] in label_pages:
        s += 0.06
    scored.append((s, it))
scored.sort(key=lambda x: -x[0])

print('\nTop 20：')
for s, it in scored[:20]:
    print('  %.2f  p%-4d  %s' % (s, it['page'], it['desc'][:50]))

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    font = ImageFont.load_default()

CELL = 120
top = scored[:24]
cols = 8
rows = (len(top) + cols - 1) // cols
sheet = Image.new('RGB', (CELL * cols, (CELL + 30) * rows), (255, 255, 255))
d0 = ImageDraw.Draw(sheet)
for i, (s, it) in enumerate(top):
    x = (i % cols) * CELL
    y = (i // cols) * (CELL + 30)
    t = Image.open(it['file']).convert('RGB')
    t.thumbnail((CELL - 6, CELL - 14))
    sheet.paste(t, (x + 3, y + 3))
    d0.text((x + 3, y + CELL - 10), 'p%d %.2f' % (it['page'], s), fill=(20, 20, 20), font=font)
sheet.save('data/tmp/wuxian_by_label.jpg', quality=92)

# 最前面几张也一并输出标注图对照
sheet2 = Image.new('RGB', (120 * len(label_files[:8]), 150), (255, 255, 255))
d1_ = ImageDraw.Draw(sheet2)
for i, f in enumerate(label_files[:8]):
    t = Image.open(f).convert('RGB')
    t.thumbnail((114, 140))
    sheet2.paste(t, (i * 120 + 3, 3))
    d1_.text((i * 120 + 4, 132), 'L%d' % (i + 1), fill=(200, 0, 0), font=font)
sheet2.save('data/tmp/wuxian_labels.jpg', quality=92)

print('\n-> data/tmp/wuxian_by_label.jpg（候选）')
print('-> data/tmp/wuxian_labels.jpg（历史标注图）')
