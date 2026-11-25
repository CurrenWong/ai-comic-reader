# -*- coding: utf-8 -*-
"""优先级重排：用「富集倍数」而不是原始后验，且排除全局高频标签。"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
OUT = 'chars/未知池排序'
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    tag_ids.append(r.split(',')[1])
tidx = {t: i for i, t in enumerate(tag_ids)}
modes = json.load(io.open('data/tmp/modes.json', encoding='utf-8'))
pages = json.load(io.open('data/tmp/pool_pages.json', encoding='utf-8'))
pool = [x for m in modes for x in m['files']]
poolmean = P[[hidx[x] for x in pool]].mean(axis=0)

SPEC = ['mustache', 'beard', 'old_man', 'hat', 'hood', 'hair_bun', 'animal_ears',
        'cat_ears', 'fox_ears', 'fangs', 'glasses', 'mask', 'eyepatch', 'horns',
        'wings', 'earring', 'japanese_clothes', 'chinese_clothes', 'kimono', 'armor',
        'cape', 'headband', 'hair_ribbon', 'ponytail', 'braid', 'twintails',
        'grey_hair', 'white_hair', 'blue_hair', 'purple_hair', 'green_hair',
        'pink_hair', 'red_hair', 'blonde_hair', 'scar', 'facepaint', 'bald', 'tattoo']
SPEC = [s for s in SPEC if s in tidx]
print('池子平均后验 >0.15 的"全局高频"标签（已排除）: %s'
      % ', '.join('%s %.2f' % (s, poolmean[tidx[s]]) for s in SPEC
                  if poolmean[tidx[s]] > 0.15))

rows = []
for k, m in enumerate(modes, 1):
    files = m['files']
    tm = P[[hidx[x] for x in files]].mean(axis=0)
    enr = []
    for s in SPEC:
        pm = float(poolmean[tidx[s]])
        mm = float(tm[tidx[s]])
        if pm > 0.15 or mm < 0.20:
            continue
        enr.append((s, mm, mm / max(pm, 0.005)))
    enr.sort(key=lambda z: -z[2])
    rows.append({'mode': k, 'n': m['n'], 'coh': m['cohesion'],
                 'spec': float(np.mean([e[2] for e in enr[:3]])) if enr else 0.0,
                 'top': enr[:4],
                 'pages': [p['page'] for p in pages if p.get('mode') == k]})
rows.sort(key=lambda r: -(r['n'] * min(r['spec'] / 5.0, 1.5)))
print('\n=== 重排后的标注优先级（规模 × 富集特异度）===')
print('  序 模式  张数  富集度  内聚度  首页   最富集的标签')
for i, r in enumerate(rows[:12], 1):
    pg = r['pages'][0] if r['pages'] else 0
    print('  %2d  %-4s %4d   %5.1f   %.2f   %-5s  %s'
          % (i, r['mode'], r['n'], r['spec'], r['coh'],
             ('第%d页' % pg) if pg else '—',
             '、'.join('%s×%.0f' % (t, e) for t, _, e in r['top'][:3]) or '无特异标签'))

W, H = 1560, 60 + 34 * (len(rows[:12]) + 2)
im = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(im)
d.rectangle([0, 0, W, 46], fill=(30, 50, 90))
d.text((12, 8), '未知角色标注优先级（规模 × 富集特异度）｜ 富集度 = 该模式该标签 / 池子平均',
       fill=(255, 255, 255), font=F_T)
d.text((12, 26), '内聚度参考：同人 1.43 / 异人 1.23（<1.23 说明这一组里混着不同的人，'
       '所以"入口页"只是让你开始扫的位置）', fill=(210, 225, 255), font=F_C)
y = 56
d.text((12, y), '序  模式   张数  富集度  内聚度  入口页   最富集的标签（倍数）',
       fill=(30, 50, 90), font=F_C)
y += 30
for i, r in enumerate(rows[:12], 1):
    pg = r['pages'][0] if r['pages'] else 0
    col = (180, 40, 40) if r['coh'] >= 1.30 else (
        (200, 130, 20) if r['coh'] >= 1.20 else (110, 110, 110))
    d.text((12, y), '%2d  %-4s  %4d   %5.1f   %.2f   %-6s  %s'
           % (i, r['mode'], r['n'], r['spec'], r['coh'],
              ('第%d页' % pg) if pg else '—',
              '、'.join('%s×%.0f' % (t, e) for t, _, e in r['top'][:3]) or '（无特异标签）'),
           fill=col, font=F_C)
    y += 34
im.save(os.path.join(OUT, '标注优先级.jpg'), quality=92)
print('\n-> %s/标注优先级.jpg' % OUT)
json.dump(rows, io.open('data/tmp/priority.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
