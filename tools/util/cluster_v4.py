# -*- coding: utf-8 -*-
"""用 20 页的 86 个「干净头」验证聚类可行性（0 API）。

特征：去黑后的 HSV 直方图 + 描述文本里的关键词
方法：余弦相似度 + 贪心聚类 + 「同格两人不能同簇」硬约束
评估：已知人物页面上的头是否聚到一起
"""
import io
import json
import math
import os
import re
from collections import Counter

import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

recs = [json.loads(l) for l in io.open('data/tmp/heads_v4.jsonl', encoding='utf-8')]
items = []
for r in recs:
    for h in r['heads']:
        p = h['file']
        if not os.path.exists(p):
            continue
        items.append({'page': int(r['page']), 'panel': r['panel'], 'file': p,
                      'desc': h.get('desc') or '', 'i': h['i']})
print('头 %d 个' % len(items))

KW = ['黑', '棕', '褐', '金', '银', '白', '灰', '蓝', '绿', '红', '紫', '粉',
      '短发', '长发', '卷发', '马尾', '髻', '刘海', '光头', '尖耳', '兽耳',
      '耳环', '耳饰', '红绳', '颈圈', '项链', '绷带', '发带', '斗笠', '帽子',
      '胡须', '络腮胡', '铠甲', '长袍', '围巾', '头巾']


def text_feat(s):
    v = Counter()
    for k in KW:
        if k in s:
            v['k:' + k] += 1.0
    for n in (2,):
        for i in range(len(s) - 1):
            g = s[i:i + 2]
            if not re.search(r'[，。、；：！？\s]', g):
                v['g:' + g] += 0.4
    return v


def color_feat(path):
    im = Image.open(path).convert('RGB')
    a = np.array(im)
    # 去掉接近纯黑的像素（背景/描边）
    m = a.sum(axis=2) > 60
    if m.sum() < 50:
        a = np.array(im.resize((32, 32)))
        m = np.ones(a.shape[:2], bool)
    a = a[m]
    hsv = np.array(Image.fromarray(np.array(im).reshape(-1, 3).reshape(np.array(im).shape))
                   .convert('HSV'))
    # 用 RGB→HSV 的简单映射：按 PIL 的 H 通道
    h = hsv[..., 0][m]
    s_ = hsv[..., 1][m]
    v_ = hsv[..., 2][m]
    hist = np.concatenate([
        np.histogram(h, bins=12, range=(0, 255))[0] / max(1, len(h)),
        np.histogram(s_, bins=3, range=(0, 255))[0] / max(1, len(s_)),
        np.histogram(v_, bins=3, range=(0, 255))[0] / max(1, len(v_)),
    ])
    return hist


raw = []
for it in items:
    c = color_feat(it['file'])
    t = text_feat(it['desc'])
    raw.append((it, c, t))

# IDF（文本）
df = Counter()
for _it, _c, t in raw:
    for k in t:
        df[k] += 1
N = len(raw)


def vec(c, t):
    parts = {}
    for j, x in enumerate(c):
        parts['c%d' % j] = float(x) * 3.0        # 颜色权重
    for k, x in t.items():
        idf = math.log(N / (1 + df[k])) + 1
        parts[k] = x * idf
    n = math.sqrt(sum(v * v for v in parts.values())) or 1.0
    return {k: v / n for k, v in parts.items()}


def cos(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(k, 0.0) for k, x in a.items())


vecs = [vec(c, t) for _it, c, t in raw]
THR = 0.55
clusters = []
for idx, v in enumerate(vecs):
    it = raw[idx][0]
    best, bi = 0.0, -1
    for i, c in enumerate(clusters):
        # 同格互斥
        if any(m['page'] == it['page'] and m['panel'] == it['panel']
               for m in c['members']):
            continue
        s = cos(v, c['center'])
        if s > best:
            best, bi = s, i
    if best >= THR:
        c = clusters[bi]
        c['members'].append(it)
        for k, x in v.items():
            c['center'][k] = c['center'].get(k, 0.0) + x
        n = math.sqrt(sum(x * x for x in c['center'].values())) or 1.0
        for k in list(c['center']):
            c['center'][k] /= n
    else:
        clusters.append({'center': dict(v), 'members': [it]})

clusters.sort(key=lambda c: -len(c['members']))
print('阈值 %.2f → 簇 %d 个' % (THR, len(clusters)))

# 已知人物页（15–34 范围内）
GOLD = {
    '清凝': {19, 21, 23, 27, 30, 33},
    '老君': {22, 25, 27, 32},
}
print('\n簇构成（前 8）：')
for i, c in enumerate(clusters[:8], 1):
    pages = sorted({m['page'] for m in c['members']})
    descs = [m['desc'][:18] for m in c['members'][:3]]
    print('  #%d  %2d 个  页 %s  %s' % (i, len(c['members']), pages[:8], ' | '.join(descs)))

print('\n已知人物验证：')
for name, pages in GOLD.items():
    best_c, best_hit = None, 0
    for c in clusters:
        hit = sum(1 for m in c['members'] if m['page'] in pages)
        if hit > best_hit:
            best_c, best_hit = c, hit
    total = sum(1 for it in items if it['page'] in pages)
    if best_c:
        cp = {m['page'] for m in best_c['members']}
        purity = best_hit / len(best_c['members'])
        print('  %s：该人页面上共 %d 个头；最大簇含其中 %d 个，簇纯度 %.0f%%，覆盖页 %s'
              % (name, total, best_hit, 100 * purity, sorted(cp)[:10]))

json.dump([{'n': len(c['members']),
            'pages': sorted({m['page'] for m in c['members']}),
            'descs': [m['desc'] for m in c['members']],
            'files': [m['file'] for m in c['members']]} for c in clusters],
          open('data/tmp/clusters_v4.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/clusters_v4.json')
