# -*- coding: utf-8 -*-
"""阈值扫描：簇数、单成员比例、已知人物的页级精确率/召回率。"""
import io
import json
import math
import os
import re
from collections import Counter

import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

it_all = []
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        if os.path.exists(h['file']):
            it_all.append({'page': int(r['page']), 'panel': r['panel'],
                           'desc': h.get('desc') or '', 'file': h['file'], 'i': h['i']})

KW = ['黑', '棕', '褐', '金', '银', '白', '灰', '蓝', '绿', '红', '紫', '粉', '橙',
      '短发', '长发', '中长发', '卷发', '直发', '马尾', '髻', '刘海', '光头', '寸头',
      '尖耳', '兽耳', '耳环', '耳饰', '红绳', '颈圈', '项链', '绷带', '发带', '斗笠',
      '帽子', '眼镜', '面具', '胡须', '络腮胡', '铠甲', '长袍', '围裙', '披风', '头巾']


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


def cf(path):
    im = Image.open(path).convert('RGB')
    a = np.array(im)
    hsv = np.array(im.convert('HSV'))
    m = a.sum(axis=2) > 60
    h, s_, v_ = hsv[..., 0][m], hsv[..., 1][m], hsv[..., 2][m]
    if len(h) < 50:
        m = np.ones(a.shape[:2], bool)
        h, s_, v_ = hsv[..., 0][m], hsv[..., 1][m], hsv[..., 2][m]
    return np.concatenate([
        np.histogram(h, bins=12, range=(0, 255))[0] / max(1, len(h)),
        np.histogram(s_, bins=3, range=(0, 255))[0] / max(1, len(s_)),
        np.histogram(v_, bins=3, range=(0, 255))[0] / max(1, len(v_))])


raw = [(it, cf(it['file']), tf(it['desc'])) for it in it_all]
df = Counter()
for _it, _c, t in raw:
    for k in t:
        df[k] += 1
N = len(raw)


def vec(c, t):
    p = {'c%d' % j: float(x) * 3.0 for j, x in enumerate(c)}
    for k, x in t.items():
        p[k] = x * (math.log(N / (1 + df[k])) + 1)
    n = math.sqrt(sum(v * v for v in p.values())) or 1.0
    return {k: v / n for k, v in p.items()}


def cos(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(k, 0.0) for k, x in a.items())


vecs = [vec(c, t) for _it, c, t in raw]
final = {x['name']: x for x in json.load(open('data/final_persons.json', encoding='utf-8'))}
covered = {it['page'] for it in it_all}

print('%5s %5s %6s %s' % ('阈值', '簇数', '单成员', '已知人物 页精确率/召回率'))
for THR in (0.55, 0.60, 0.65, 0.70, 0.75, 0.80):
    clusters = []
    for idx, v in enumerate(vecs):
        it = raw[idx][0]
        best, bi = 0.0, -1
        for i, c in enumerate(clusters):
            if any(m['page'] == it['page'] and m['panel'] == it['panel'] for m in c['members']):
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
    sizes = [len(c['members']) for c in clusters]
    parts = []
    for name, info in final.items():
        pages = set(info.get('pages', [])) & covered
        if not pages:
            continue
        best = max(clusters, key=lambda c: len({m['page'] for m in c['members']} & pages))
        cp = {m['page'] for m in best['members']}
        inter = cp & pages
        parts.append('%s %.0f%%/%.0f%%' % (name[:2], 100 * len(inter) / max(1, len(cp)),
                                           100 * len(inter) / len(pages)))
    print('%5.2f %5d %5.0f%%  %s' % (THR, len(clusters),
                                    100.0 * sum(1 for s in sizes if s == 1) / len(clusters),
                                    '  '.join(parts)))
