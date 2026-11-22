# -*- coding: utf-8 -*-
"""找「无限」：按描述特征搜索（绷带/水滴耳饰/白布条，排除大圆环），按簇汇总。"""
import io
import json
import os
import re

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

cl = {c['id']: c for c in json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))}

PLUS = [('绷带', 3.0), ('白布', 2.5), ('水滴', 3.0), ('白布条', 3.0),
        ('头带', 1.0), ('额带', 1.0), ('白带', 1.5), ('绷', 2.0),
        ('深蓝', 1.0), ('蓝发', 1.0), ('蓝', 0.5)]
MINUS = [('大圆', 3.0), ('圆环', 2.0), ('双髻', 1.5), ('尖耳', 1.5), ('红绳', 1.0)]

# 逐头打分
hits = []
for cid, c in cl.items():
    for f, d in zip(c['files'], c['descs']):
        s = sum(w for k, w in PLUS if k in d) - sum(w for k, w in MINUS if k in d)
        if s >= 2.0:
            hits.append((s, cid, f, d))

print('命中头 %d 个' % len(hits))
by_c = {}
for s, cid, f, d in hits:
    by_c.setdefault(cid, []).append((s, f, d))

rank = sorted(by_c.items(), key=lambda kv: (-len(kv[1]), -sum(x[0] for x in kv[1])))
print('\n按簇汇总：')
for cid, lst in rank[:8]:
    c = cl[cid]
    print('  %s  命中 %2d/%2d  页 %d  %s' % (cid, len(lst), c['n'], len(c['pages']), lst[0][2][:40]))

# 拼图：前 5 个簇的命中图
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception:
    font = ImageFont.load_default()

CELL = 120
tops = rank[:5]
W = CELL * 8
H = (CELL + 24) * len(tops)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d0 = ImageDraw.Draw(sheet)
y = 0
for cid, lst in tops:
    d0.text((4, y + 2), '%s  命中 %d/%d  %s'
            % (cid, len(lst), cl[cid]['n'], lst[0][2][:36]), fill=(25, 25, 25), font=font)
    for i, (_s, f, _d) in enumerate(lst[:8]):
        if not os.path.exists(f):
            continue
        t = Image.open(f).convert('RGB')
        t.thumbnail((CELL - 6, CELL - 6))
        sheet.paste(t, (i * CELL + 3, y + 22))
    y += CELL + 24
sheet.save('data/tmp/find_wuxian.jpg', quality=92)
print('\n-> data/tmp/find_wuxian.jpg')
