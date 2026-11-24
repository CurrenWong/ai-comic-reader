# -*- coding: utf-8 -*-
"""最终交付：带证据的标注表 + 待判队列（最不确定优先）+ 带证据的待判卡 PNG。"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
COLOR = {'清凝': (30, 100, 220), '老君': (200, 40, 40),
         '无限': (20, 150, 90), '玄离': (130, 60, 190)}
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)

heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
proto = json.load(io.open('data/tmp/prototypes.json', encoding='utf-8'))
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[os.path.basename(en['file'].replace('\\', '/'))] = p
lab_idx = np.array([hidx[f] for f in who if f in hidx])
lab_y = np.array([who[os.path.basename(heads[i])] for i in lab_idx])

# ---- 类间特异的证据：某标签对本人的后验 vs 对其他三人的中位数 ----
EV = ['headband', 'purple_eyes', 'yellow_eyes', 'green_eyes', 'blue_eyes',
      'brown_eyes', 'red_eyes', 'grey_eyes', 'black_hair', 'brown_hair',
      'short_hair', 'long_hair', 'fangs', 'hair_ribbon', 'hair_bow', 'beard',
      'mustache', 'animal_ears', 'earring', 'ponytail', 'hair_bun', 'braid']
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    tag_ids.append(r.split(',')[1])
tidx = {t: i for i, t in enumerate(tag_ids)}
EV = [t for t in EV if t in tidx]
ev_cols = np.array([tidx[t] for t in EV])
other_med = {}
for t, j in zip(EV, ev_cols):
    for p in PEOPLE:
        sel = lab_idx[lab_y == p]
        om = [q for q in PEOPLE if q != p]
        o = np.concatenate([P[lab_idx[lab_y == q], j] for q in om])
        other_med[(t, p)] = float(np.median(o))

rows = json.load(io.open('data/tmp/labeled_with_evidence.json', encoding='utf-8'))


def best_evidence(gi, p, k=3):
    items = []
    for t in EV:
        v = float(P[gi, tidx[t]])
        om = other_med[(t, p)]
        items.append((t, v, om, v - om))
    items.sort(key=lambda z: -(z[3] * min(1.0, z[1] * 2)))
    return items[:k]


out = []
for r in rows:
    gi = hidx[r['file']]
    ev = best_evidence(gi, r['label'])
    out.append({'file': r['file'], 'label': r['label'], 'label2': r['label2'],
                'margin': r['margin'], 'maxsim': r['maxsim'],
                'confirmed': r['confirmed'],
                'evidence': '; '.join('%s=%.2f(他人%.2f)' % (t, v, om)
                                      for t, v, om, _ in ev)})
json.dump(out, io.open('data/tmp/labeled_with_evidence.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

print('=== 证据样例 ===')
for p in PEOPLE:
    for r in [x for x in out if x['label'] == p and x['confirmed'] == p][:1]:
        print('  %s：%s' % (p, r['evidence']))

amb = sorted([r for r in out if r['margin'] < 0.04], key=lambda r: r['margin'])
direct = [r for r in out if r['margin'] >= 0.04]
print('\n直给 %d 张 / 待人眼 %d 张' % (len(direct), len(amb)))
print('待人眼里已确认过的 %d 张（这些是已知的难例）'
      % sum(1 for r in amb if r['confirmed']))

# ---- 带证据的待判卡：最不确定的 24 张 ----
import textwrap

CELL, ROW = 200, 214
sel = amb[:24]
im = Image.new('RGB', (3 * CELL, 8 * ROW + 44), (255, 255, 255))
d = ImageDraw.Draw(im)
d.text((8, 10), '待人眼队列（越靠前越需要人眼）｜ 每格：推荐判定 + 证据(标签=后验)',
       fill=(150, 0, 0), font=F_T)
for i, r in enumerate(sel):
    col, row = i % 3, i // 3
    x, y = col * CELL, 44 + row * ROW
    t = Image.open(H4 + r['file']).convert('RGB')
    t.thumbnail((CELL - 12, CELL - 12))
    im.paste(t, (x + 6, y + 2))
    d.rectangle([x + 6, y + 2, x + 6 + t.width, y + 2 + t.height],
                outline=COLOR.get(r['label'], (150, 150, 150)), width=2)
    d.text((x + 6, y + t.height + 6), r['file'][:11], fill=(70, 70, 70), font=F_C)
    d.text((x + 6, y + t.height + 22), '判 %s（次 %s）' % (r['label'], r['label2']),
           fill=COLOR.get(r['label'], (0, 0, 0)), font=F_C)
    d.text((x + 6, y + t.height + 38), 'margin %.3f' % r['margin'],
           fill=(90, 90, 90), font=F_C)
    # 证据：缩写成「标签=后验」，逐行换行
    short = ' '.join(part.split('=')[0] + '=' + part.split('=')[1].split('(')[0]
                     for part in r['evidence'].split('; '))
    lines = textwrap.wrap(short, width=16)[:4]
    for k, ln in enumerate(lines):
        d.text((x + 6, y + t.height + 54 + k * 16), ln, fill=(40, 90, 40), font=F_C)
im.save('chars/角色卡/待人眼队列_前24.jpg', quality=92)
print('-> chars/角色卡/待人眼队列_前24.jpg')

# ---- 待判队列 CSV ----
with io.open('data/tmp/待人眼队列.csv', 'w', encoding='utf-8-sig', newline='') as f:
    import csv
    w = csv.writer(f)
    w.writerow(['序号', '文件', '推荐判定', '次选', 'margin', 'maxsim', '证据',
                '已确认真值'])
    for i, r in enumerate(amb, 1):
        w.writerow([i, r['file'], r['label'], r['label2'], r['margin'], r['maxsim'],
                    r['evidence'], r['confirmed'] or ''])
print('-> data/tmp/待人眼队列.csv（%d 行）' % len(amb))
