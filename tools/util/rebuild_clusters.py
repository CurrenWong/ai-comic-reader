# -*- coding: utf-8 -*-
"""重建聚类（全书 3387 头），并把已命名人物带过去，输出新的待命名清单。"""
import io
import json
import math
import os
import re
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

# —— 读头 ——
it_all = []
seen = set()
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        if h['file'] in seen or not os.path.exists(h['file']):
            continue
        seen.add(h['file'])
        it_all.append({'page': int(r['page']), 'panel': r['panel'],
                       'file': h['file'], 'desc': h.get('desc') or ''})
print('头 %d 个，覆盖 %d 页' % (len(it_all), len({x['page'] for x in it_all})))

# —— 特征 ——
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


vecs = [tv(t) for t in ts]
THR = 0.55
clusters = []
for idx, v in enumerate(vecs):
    it = it_all[idx]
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
print('簇 %d 个，单成员 %d（%.0f%%）' % (len(clusters),
                                          sum(1 for s in sizes if s == 1),
                                          100.0 * sum(1 for s in sizes if s == 1) / len(clusters)))

# —— 已命名人物带过来 ——
old = {c['id']: c for c in json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))}
names = json.load(open('data/names_k.json', encoding='utf-8'))
file2new = {}
for i, c in enumerate(clusters, 1):
    for m in c['members']:
        file2new[m['file']] = 'N%03d' % i

person_files = {}
for name, v in names.items():
    fs = []
    for cid in v.get('clusters', []):
        if cid in old:
            fs += old[cid]['files']
    fs += v.get('files', [])
    fs = [f for f in fs if f in file2new and f not in set(v.get('exclude', []))]
    person_files[name] = list(dict.fromkeys(fs))
    print('  %s：%d 张' % (name, len(person_files[name])))

# 已命名文件从通用簇里剔除
named_set = {f for fs in person_files.values() for f in fs}
for c in clusters:
    c['members'] = [m for m in c['members'] if m['file'] not in named_set]

# 重新编号
clusters = [c for c in clusters if c['members']]
clusters.sort(key=lambda c: -len(c['members']))

# 一致性
for i, c in enumerate(clusters, 1):
    c['id'] = 'K%03d' % i
    vs = [tv(tf(m['desc'])) for m in c['members']]
    best = 0.0
    for j in range(len(vs)):
        s = sum(cos(vs[j], vs[k]) for k in range(len(vs)) if k != j) / max(1, len(vs) - 1)
        best = max(best, s)
    c['cons'] = round(best, 2)
    c['pages'] = sorted({m['page'] for m in c['members']})
    c['files'] = [m['file'] for m in c['members']]
    c['descs'] = [m['desc'] for m in c['members']]

sizes = [len(c['members']) for c in clusters]
print('\n剔除已命名后：簇 %d，单成员 %.0f%%' % (len(clusters),
                                            100.0 * sum(1 for s in sizes if s == 1) / len(clusters)))

out = [{'id': c['id'], 'n': c['n'] if 'n' in c else len(c['members']),
        'pages': c['pages'], 'files': c['files'], 'descs': c['descs'],
        'cons': c['cons']} for c in clusters]
json.dump(out, open('data/tmp/clusters_v2.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
json.dump(person_files, open('data/names_k_files.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('-> data/tmp/clusters_v2.json, data/names_k_files.json')

# 待命名清单（≥8 成员，按页数）
cand = [c for c in out if c['n'] >= 8]
cand.sort(key=lambda c: (-len(c['pages']), -c['n']))
print('\n待命名簇（≥8 成员）：%d 个，前 14：' % len(cand))
for c in cand[:14]:
    print('  %s %3d 个 %3d 页 c%.2f  %s' % (c['id'], c['n'], len(c['pages']),
                                           c['cons'], c['descs'][0][:40]))

with io.open('chars/命名表_第3批.csv', 'w', encoding='utf-8-sig') as f:
    f.write('簇号,成员数,页数,一致性,代表描述,出现页,名字\n')
    for c in cand[:16]:
        f.write('%s,%d,%d,%.2f,"%s","%s",\n' % (c['id'], c['n'], len(c['pages']),
                                                 c['cons'],
                                                 c['descs'][0].replace('"', ' '),
                                                 ','.join(str(p) for p in c['pages'][:20])))
print('-> chars/命名表_第3批.csv')

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception:
    font = ImageFont.load_default()
CELL = 110
tops = cand[:14]
sheet = Image.new('RGB', (CELL * 8, (CELL + 24) * len(tops)), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for c in tops:
    d.text((4, y + 2), '%s %d个 %d页 c%.2f  %s' % (c['id'], c['n'], len(c['pages']),
                                                  c['cons'], c['descs'][0][:34]),
           fill=(25, 25, 25), font=font)
    for i, f in enumerate(c['files'][:8]):
        if not os.path.exists(f):
            continue
        t = Image.open(f).convert('RGB')
        t.thumbnail((CELL - 6, CELL - 6))
        sheet.paste(t, (i * CELL + 3, y + 22))
    y += CELL + 24
sheet.save('data/tmp/batch3.jpg', quality=92)
print('-> data/tmp/batch3.jpg')
