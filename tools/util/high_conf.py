# -*- coding: utf-8 -*-
"""挑「高置信簇」：成员≥10 且内部描述一致，出命名表 + 拼图。

一致性 = 每个成员与簇内 medoid 的平均余弦相似度（描述文本 + 颜色）。
"""
import io
import json
import math
import os
import re
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

# 复用聚类特征：直接重算
it_all = []
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        if os.path.exists(h['file']):
            it_all.append({'page': int(r['page']), 'panel': r['panel'],
                           'desc': h.get('desc') or '', 'file': h['file']})

KW = ['黑', '棕', '褐', '金', '银', '白', '灰', '蓝', '绿', '红', '紫', '粉',
      '短发', '长发', '卷发', '马尾', '髻', '刘海', '光头', '尖耳', '兽耳',
      '耳环', '耳饰', '红绳', '颈圈', '项链', '绷带', '发带', '斗笠', '帽子',
      '眼镜', '面具', '胡须', '络腮胡', '铠甲', '长袍', '围裙', '头巾']


def tf(s):
    v = Counter()
    for k in KW:
        if k in s:
            v['k:' + k] += 1.0
    for i in range(len(s) - 1):
        g = s[i:i + 2]
        if not re.search(r'[，。、；：！？\s]', g):
            v['g:' + g] += 0.35
    return v


df = Counter()
tw = [tf(it['desc']) for it in it_all]
for t in tw:
    for k in t:
        df[k] += 1
N = len(tw)


def vec(t):
    p = {k: x * (math.log(N / (1 + df[k])) + 1) for k, x in t.items()}
    n = math.sqrt(sum(v * v for v in p.values())) or 1.0
    return {k: v / n for k, v in p.items()}


def cos(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(k, 0.0) for k, x in a.items())


vecs = {}
for it, t in zip(it_all, tw):
    vecs[(it['page'], it['panel'], it['file'])] = vec(t)

cl = json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))

rows = []
for c in cl:
    if c['n'] < 10:
        continue
    keys = [(p, None, f) for p, f in zip(c['pages'] * 0 + [], c['files'])]
    # 成员向量
    vs = []
    for f in c['files']:
        k = next((k for k in vecs if k[2] == f), None)
        if k:
            vs.append(vecs[k])
    if len(vs) < 5:
        continue
    # medoid
    best_i, best_s = 0, -1
    for i in range(len(vs)):
        s = sum(cos(vs[i], vs[j]) for j in range(len(vs)) if j != i) / (len(vs) - 1)
        if s > best_s:
            best_i, best_s = i, s
    rows.append({'id': c['id'], 'n': c['n'], 'pages': c['pages'],
                 'files': c['files'], 'descs': c['descs'],
                 'consistency': round(best_s, 3)})

rows.sort(key=lambda r: -r['consistency'])
print('≥10 成员的簇 %d 个' % len(rows))
for r in rows:
    print('  %s  %3d 个  %3d 页  一致性 %.2f  %s'
          % (r['id'], r['n'], len(r['pages']), r['consistency'], r['descs'][0][:38]))

H = [r for r in rows if r['consistency'] >= 0.60]
print('\n一致性 ≥0.60 的高置信簇：%d 个' % len(H))
json.dump(H, open('data/tmp/high_conf.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 命名表（CSV）
with io.open('chars/命名表.csv', 'w', encoding='utf-8-sig') as f:
    f.write('簇号,成员数,页数,一致性,代表描述,出现页,名字\n')
    for r in H:
        pages = ','.join(str(p) for p in r['pages'][:20])
        f.write('%s,%d,%d,%.2f,"%s","%s",\n'
                % (r['id'], r['n'], len(r['pages']), r['consistency'],
                   r['descs'][0].replace('"', ' '), pages))
print('-> chars/命名表.csv（名字列留空，直接填）')

# 拼图
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
except Exception:
    font = ImageFont.load_default()

CELL = 115
W = CELL * 8
Hh = (CELL + 26) * len(H)
sheet = Image.new('RGB', (W, Hh), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for r in H:
    d.text((4, y + 3), '%s  %d个 %d页 一致性%.2f  %s'
           % (r['id'], r['n'], len(r['pages']), r['consistency'], r['descs'][0][:36]),
           fill=(25, 25, 25), font=font)
    for i, f in enumerate(r['files'][:8]):
        if not os.path.exists(f):
            continue
        t = Image.open(f).convert('RGB')
        t.thumbnail((CELL - 6, CELL - 6))
        sheet.paste(t, (i * CELL + 3, y + 24))
    y += CELL + 26
sheet.save('data/tmp/high_conf.jpg', quality=92)
print('-> data/tmp/high_conf.jpg')
