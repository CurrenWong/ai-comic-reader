# -*- coding: utf-8 -*-
"""按规则给剩余簇自动分类：老君(蓝+有绑带/大圆耳环)、无限(浅灰蓝+无绑带)、玄离(尖耳+红绳)、其他。"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of.setdefault(h['file'], h.get('desc') or '')


def hair_rgb(path):
    im = Image.open(path).convert('RGB').resize((64, 64))
    a = np.array(im).astype(float)
    top = a[:30]
    mx = top.max(axis=2)
    mn = top.min(axis=2)
    m = ((mx - mn) > 20) & (mx > 60) & (mx < 235)
    if m.sum() < 40:
        m = (mx > 60) & (mx < 235)
    if m.sum() < 20:
        return None
    return np.median(top[m], axis=0)


clusters = json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))
named = json.load(open('data/names_k_files.json', encoding='utf-8'))
named_files = {f for fs in named.values() for f in fs}

BAND = ('头带', '额带', '白带', '黑带', '绷带')
rows = []
for c in clusters:
    fs = [f for f in c['files'] if f not in named_files]
    if len(fs) < 6:
        continue
    vals = [hair_rgb(f) for f in fs if os.path.exists(f)]
    vals = [v for v in vals if v is not None]
    if len(vals) < 5:
        continue
    arr = np.array(vals)
    med = np.median(arr, axis=0)
    sat = float(np.median((arr.max(axis=1) - arr.min(axis=1)) / np.maximum(1, arr.max(axis=1))))
    ds = ' '.join(desc_of.get(f, '') for f in fs[:40])
    band_ratio = sum(1 for d in [desc_of.get(f, '') for f in fs] if any(b in d for b in BAND)) / len(fs)
    bigear = sum(1 for d in [desc_of.get(f, '') for f in fs] if '大圆' in d or '圆环' in d) / len(fs)
    # 蓝发判定：蓝通道需明显高于红通道（排除黑发/灰发）
    blue = (med[2] - med[0]) >= 15 and med[2] >= med[1] and sat >= 0.15
    ear_ratio = sum(1 for d in [desc_of.get(f, '') for f in fs] if '尖耳' in d) / len(fs)
    if ear_ratio >= 0.4:
        label = '玄离'
    elif band_ratio >= 0.4 or bigear >= 0.3:
        label = '老君'
    elif blue and sat < 0.33:
        label = '无限'
    else:
        label = '其他'
    rows.append({'id': c['id'], 'n': len(fs), 'pages': len(c['pages']),
                 'rgb': [int(v) for v in med], 'sat': round(sat, 2),
                 'band': round(band_ratio, 2), 'ear': round(ear_ratio, 2),
                 'label': label,
                 'desc': c['descs'][0] if c['descs'] else '', 'files': fs[:8]})

from collections import Counter
print('自动分类统计：', dict(Counter(r['label'] for r in rows)))
print('\n判为无限/老君的簇（可核对）：')
for r in sorted([x for x in rows if x['label'] in ('无限', '老君')],
                key=lambda x: (-x['pages'], -x['n']))[:16]:
    print('  %-6s %-4s %3d个 %3d页 RGB%s sat%.2f 带%.0f%%  %s'
          % (r['id'], r['label'], r['n'], r['pages'], r['rgb'], r['sat'],
             r['band'] * 100, r['desc'][:34]))

json.dump(rows, open('data/tmp/auto_labels.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception:
    font = ImageFont.load_default()
picks = [r for r in rows if r['label'] in ('无限', '老君')][:14]
CELL = 120
sheet = Image.new('RGB', (CELL * 8, (CELL + 26) * len(picks)), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for r in picks:
    d.text((4, y + 2), '%s → %s  %d个 %d页 sat%.2f 带%.0f%%'
           % (r['id'], r['label'], r['n'], r['pages'], r['sat'], r['band'] * 100),
           fill=(25, 25, 25), font=font)
    for i, f in enumerate(r['files'][:8]):
        if not os.path.exists(f):
            continue
        t = Image.open(f).convert('RGB')
        t.thumbnail((CELL - 6, CELL - 6))
        sheet.paste(t, (i * CELL + 3, y + 22))
    y += CELL + 26
sheet.save('data/tmp/auto_labels.jpg', quality=92)
print('\n-> data/tmp/auto_labels.jpg')
