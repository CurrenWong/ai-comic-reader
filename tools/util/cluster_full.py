# -*- coding: utf-8 -*-
"""对全书 999 个干净头做聚类，并与已知人物对标。"""
import io
import json
import math
import os
import re
from collections import Counter

import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

SRC = 'data/tmp/heads_full.jsonl'
it_all = []
for line in io.open(SRC, encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        if not os.path.exists(h['file']):
            continue
        it_all.append({'page': int(r['page']), 'panel': r['panel'], 'file': h['file'],
                       'desc': h.get('desc') or '', 'i': h['i']})
print('头 %d 个，覆盖页 %d' % (len(it_all), len({x['page'] for x in it_all})))

KW = ['黑', '棕', '褐', '金', '银', '白', '灰', '蓝', '绿', '红', '紫', '粉', '橙',
      '短发', '长发', '中长发', '卷发', '直发', '马尾', '髻', '刘海', '光头', '寸头',
      '尖耳', '兽耳', '耳环', '耳饰', '红绳', '颈圈', '项链', '绷带', '发带', '斗笠',
      '帽子', '眼镜', '面具', '胡须', '络腮胡', '铠甲', '长袍', '围裙', '披风', '头巾']


def text_feat(s):
    v = Counter()
    for k in KW:
        if k in s:
            v['k:' + k] += 1.0
    for i in range(len(s) - 1):
        g = s[i:i + 2]
        if not re.search(r'[，。、；：！？\s]', g):
            v['g:' + g] += 0.35
    return v


def color_feat(path):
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
        np.histogram(v_, bins=3, range=(0, 255))[0] / max(1, len(v_)),
    ])


raw = [(it, color_feat(it['file']), text_feat(it['desc'])) for it in it_all]
df = Counter()
for _i, _c, t in raw:
    for k in t:
        df[k] += 1
N = len(raw)


def vec(c, t):
    parts = {'c%d' % j: float(x) * 3.0 for j, x in enumerate(c)}
    for k, x in t.items():
        parts[k] = x * (math.log(N / (1 + df[k])) + 1)
    n = math.sqrt(sum(v * v for v in parts.values())) or 1.0
    return {k: v / n for k, v in parts.items()}


def cos(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(k, 0.0) for k, x in a.items())


vecs = [vec(c, t) for _i, c, t in raw]
THR = 0.55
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

clusters.sort(key=lambda c: -len(c['members']))
sizes = [len(c['members']) for c in clusters]
print('\n簇 %d 个；单成员 %d（%.0f%%）；≥3 成员 %d'
      % (len(clusters), sum(1 for s in sizes if s == 1),
         100.0 * sum(1 for s in sizes if s == 1) / len(clusters),
         sum(1 for s in sizes if s >= 3)))

print('\n前 15 簇：')
for i, c in enumerate(clusters[:15], 1):
    pages = sorted({m['page'] for m in c['members']})
    rep = Counter(m['desc'] for m in c['members']).most_common(1)[0][0]
    print('  #%-2d %3d 个  %3d 页  %s' % (i, len(c['members']), len(pages), rep[:46]))

# 与已知人物对标
final = {x['name']: x for x in json.load(open('data/final_persons.json', encoding='utf-8'))}
by_page = {}
for it in it_all:
    by_page.setdefault(it['page'], []).append(it)

print('\n已知人物（用 final_persons 的页面集）：')
for name, info in final.items():
    pages = set(info.get('pages', []))
    heads = [it for it in it_all if it['page'] in pages]
    if not heads:
        print('  %s：覆盖页内无头图' % name)
        continue
    best, bc = 0, None
    for c in clusters:
        hit = sum(1 for m in c['members'] if m['page'] in pages)
        if hit > best:
            best, bc = hit, c
    print('  %-4s 该人页面上有 %3d 个头；最大簇占 %3d 个（该簇共 %d 个，纯度 %.0f%%），覆盖 %d 页'
          % (name, len(heads), best, len(bc['members']),
             100.0 * best / len(bc['members']), len({m['page'] for m in bc['members']})))

out = []
for i, c in enumerate(clusters, 1):
    out.append({'id': 'K%02d' % i, 'n': len(c['members']),
                'pages': sorted({m['page'] for m in c['members']}),
                'descs': [m['desc'] for m in c['members']],
                'files': [m['file'] for m in c['members']]})
json.dump(out, open('data/tmp/clusters_full.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/clusters_full.json')
