# -*- coding: utf-8 -*-
"""对比：分簇时颜色向量的权重（0=纯文本，1、3、6=混合），看哪个更好。

评价指标（对 4 个已确认人物）：
  簇数 / 单成员比例
  页级精确率：簇的页集合与该人已知页集合的交集 / 簇页数
  页级召回率：交集 / 该人已知页数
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

it_all, seen = [], set()
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        if h['file'] in seen or not os.path.exists(h['file']):
            continue
        seen.add(h['file'])
        it_all.append({'page': int(r['page']), 'panel': r['panel'],
                       'file': h['file'], 'desc': h.get('desc') or ''})

KW = ['黑', '棕', '褐', '金', '银', '白', '灰', '蓝', '绿', '红', '紫', '粉',
      '短发', '长发', '中长发', '卷发', '直发', '马尾', '髻', '刘海', '光头', '寸头',
      '尖耳', '兽耳', '耳环', '耳饰', '水滴', '红绳', '颈圈', '项链', '绷带', '白布',
      '发带', '头带', '额带', '胡须', '络腮胡', '铠甲', '长袍', '围裙', '头巾', '黑衣']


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
        np.histogram(h, bins=12, range=(0, 255))[0] / max(1, len(h)),
        np.histogram(s_, bins=3, range=(0, 255))[0] / max(1, len(s_)),
        np.histogram(v_, bins=3, range=(0, 255))[0] / max(1, len(v_))])
    n = np.linalg.norm(f) or 1.0
    return f / n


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


texts = [tv(t) for t in ts]
colors = [cf(it['file']) for it in it_all]

final = {x['name']: x for x in json.load(open('data/final_persons.json', encoding='utf-8'))}
covered = {it['page'] for it in it_all}


def cos(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(k, 0.0) for k, x in a.items())


def cluster(w_color, thr=0.55):
    centers = []
    members = []
    for i, it in enumerate(it_all):
        v = dict(texts[i])
        if w_color:
            for j, x in enumerate(colors[i]):
                v['c%d' % j] = float(x) * w_color
        n = math.sqrt(sum(x * x for x in v.values())) or 1.0
        v = {k: x / n for k, x in v.items()}
        best, bi = 0.0, -1
        for j, c in enumerate(centers):
            if any(m['page'] == it['page'] and m['panel'] == it['panel']
                   for m in members[j]):
                continue
            s = cos(v, c)
            if s > best:
                best, bi = s, j
        if best >= thr:
            c = centers[bi]
            members[bi].append(it)
            for k, x in v.items():
                c[k] = c.get(k, 0.0) + x
            nn = math.sqrt(sum(x * x for x in c.values())) or 1.0
            for k in list(c):
                c[k] /= nn
        else:
            centers.append(dict(v))
            members.append([it])
    return members


print('%-8s %6s %8s %s' % ('颜色权重', '簇数', '单成员', '各人物 页精确率/召回率'))
for w in (0, 1, 3, 6):
    ms = cluster(w)
    sizes = [len(m) for m in ms]
    parts = []
    for name, info in final.items():
        pages = set(info.get('pages', [])) & covered
        if not pages:
            continue
        best = max(ms, key=lambda m: len({x['page'] for x in m} & pages))
        cp = {x['page'] for x in best}
        inter = cp & pages
        parts.append('%s %.0f/%.0f' % (name[:2], 100 * len(inter) / max(1, len(cp)),
                                       100 * len(inter) / len(pages)))
    print('%-8s %6d %7.0f%%  %s' % (w, len(ms),
                                    100.0 * sum(1 for s in sizes if s == 1) / len(ms),
                                    '  '.join(parts)))
