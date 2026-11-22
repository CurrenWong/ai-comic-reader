# -*- coding: utf-8 -*-
"""第 2 批待命名簇：排除已命名簇，按页数排序，出表 + 拼图。"""
import io
import json
import math
import os
import re
from collections import Counter

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

NAMED = {'K06', 'K02', 'K07', 'K09', 'K10', 'K17', 'K20'}

it_all = []
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        if os.path.exists(h['file']):
            it_all.append({'page': int(r['page']), 'desc': h.get('desc') or '',
                           'file': h['file']})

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
for it in it_all:
    for k in tf(it['desc']):
        df[k] += 1
N = len(it_all)


def vec(s):
    p = {}
    for k, x in tf(s).items():
        p[k] = x * (math.log(N / (1 + df[k])) + 1)
    n = math.sqrt(sum(v * v for v in p.values())) or 1.0
    return {k: v / n for k, v in p.items()}


def cos(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(k, 0.0) for k, x in a.items())


cl = json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))
rows = []
for c in cl:
    if c['id'] in NAMED or c['n'] < 6:
        continue
    vs = [vec(d) for d in c['descs']]
    best = 0.0
    for i in range(len(vs)):
        s = sum(cos(vs[i], vs[j]) for j in range(len(vs)) if j != i) / max(1, len(vs) - 1)
        best = max(best, s)
    rows.append({'id': c['id'], 'n': c['n'], 'pages': c['pages'],
                 'files': c['files'], 'descs': c['descs'], 'cons': round(best, 2)})

rows.sort(key=lambda r: (-len(r['pages']), -r['n']))
print('待命名簇（≥6 成员）：%d 个，取前 12' % len(rows))
for r in rows[:12]:
    print('  %s  %2d 个  %2d 页  一致性 %.2f  %s'
          % (r['id'], r['n'], len(r['pages']), r['cons'], r['descs'][0][:40]))

top = rows[:12]
with io.open('chars/命名表_第2批.csv', 'w', encoding='utf-8-sig') as f:
    f.write('簇号,成员数,页数,一致性,代表描述,出现页,名字\n')
    for r in top:
        f.write('%s,%d,%d,%.2f,"%s","%s",\n'
                % (r['id'], r['n'], len(r['pages']), r['cons'],
                   r['descs'][0].replace('"', ' '),
                   ','.join(str(p) for p in r['pages'][:20])))
print('-> chars/命名表_第2批.csv')

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception:
    font = ImageFont.load_default()

CELL = 110
W = CELL * 8
H = (CELL + 24) * len(top)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for r in top:
    d.text((4, y + 2), '%s  %d个 %d页 c%.2f  %s'
           % (r['id'], r['n'], len(r['pages']), r['cons'], r['descs'][0][:34]),
           fill=(25, 25, 25), font=font)
    for i, f in enumerate(r['files'][:8]):
        if not os.path.exists(f):
            continue
        t = Image.open(f).convert('RGB')
        t.thumbnail((CELL - 6, CELL - 6))
        sheet.paste(t, (i * CELL + 3, y + 22))
    y += CELL + 24
sheet.save('data/tmp/batch2.jpg', quality=92)
print('-> data/tmp/batch2.jpg')
