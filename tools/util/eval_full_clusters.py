# -*- coding: utf-8 -*-
"""按「页集合」评估：每个已知人物挑最优簇，算页级精确率/召回率 + 出拼图。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

cl = json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))
final = {x['name']: x for x in json.load(open('data/final_persons.json', encoding='utf-8'))}
covered = set()
for c in cl:
    covered |= set(c['pages'])

print('%-5s %5s %6s %6s %6s %6s' % ('人物', '头数', '簇页', '命中页', '精确率', '召回率'))
best_map = {}
for name, info in final.items():
    pages = set(info.get('pages', [])) & covered
    if not pages:
        continue
    best = max(cl, key=lambda c: len(set(c['pages']) & pages))
    cp = set(best['pages'])
    inter = cp & pages
    prec = len(inter) / max(1, len(cp))
    rec = len(inter) / max(1, len(pages))
    best_map[name] = best
    print('%-5s %5d %6d %6d %5.0f%% %5.0f%%'
          % (name, best['n'], len(cp), len(inter), 100 * prec, 100 * rec))

# 拼图：前 12 个簇
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception:
    font = ImageFont.load_default()

CELL = 110
tops = [c for c in cl if c['n'] >= 4][:12]
W = CELL * 8
H = (CELL + 24) * len(tops)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for c in tops:
    d.text((4, y + 2), '%s  %d 个  %d 页  %s' % (c['id'], c['n'], len(c['pages']),
                                                c['descs'][0][:40]),
           fill=(30, 30, 30), font=font)
    for i, f in enumerate(c['files'][:8]):
        if not os.path.exists(f):
            continue
        t = Image.open(f).convert('RGB')
        t.thumbnail((CELL - 6, CELL - 6))
        sheet.paste(t, (i * CELL + 3, y + 20))
    y += CELL + 24
sheet.save('data/tmp/full_clusters.jpg', quality=92)
print('\n-> data/tmp/full_clusters.jpg（前 12 个 ≥4 成员的簇）')
