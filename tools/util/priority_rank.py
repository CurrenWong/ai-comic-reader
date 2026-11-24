# -*- coding: utf-8 -*-
"""候选角色优先级 = 规模 × 属性特异度。
属性特异度：该模式在"特异性标签"上的平均后验（排除 male_focus/black_hair 这类人人都有的）。
输出：优先级表 PNG + 前几个模式的首张图页。
"""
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

# 特异性标签（能区分角色的：服装/饰品/面部特征/非自然色）
SPEC = ['mustache', 'beard', 'colored_skin', 'old_man', 'hat', 'hood', 'hair_bun',
        'animal_ears', 'cat_ears', 'fox_ears', 'fangs', 'glasses', 'mask', 'eyepatch',
        'horns', 'wings', 'earring', 'japanese_clothes', 'chinese_clothes', 'kimono',
        'armor', 'cape', 'headband', 'hair_ribbon', 'ponytail', 'braid', 'twintails',
        'grey_hair', 'white_hair', 'blue_hair', 'purple_hair', 'green_hair',
        'pink_hair', 'red_hair', 'blonde_hair', 'scar', 'facepaint', 'bald']
SPEC = [s for s in SPEC if s in tidx]

rows = []
for k, m in enumerate(modes, 1):
    files = m['files']
    tm = P[[hidx[x] for x in files]].mean(axis=0)
    spec_vals = sorted(((s, float(tm[tidx[s]])) for s in SPEC), key=lambda z: -z[1])
    spec_score = float(np.mean([v for _, v in spec_vals[:3]]))
    rows.append({'mode': k, 'n': m['n'], 'coh': m['cohesion'],
                 'spec': spec_score, 'top': spec_vals[:5],
                 'pages': [p['page'] for p in pages if p.get('mode') == k]})
rows.sort(key=lambda r: -(r['n'] * min(r['spec'], 1.0)))
print('=== 标注优先级（规模 × 属性特异度）===')
print('  序 模式  张数  特异度  内聚度  该模式首页  属性线索')
for i, r in enumerate(rows[:12], 1):
    pg = r['pages'][0] if r['pages'] else '—'
    print('  %2d  %-4s %4d   %.2f   %.2f   第%-3s页  %s'
          % (i, r['mode'], r['n'], r['spec'], r['coh'], pg,
             '、'.join('%s %.2f' % (t, v) for t, v in r['top'][:3])))

# 汇总 PNG
W, H = 1500, 60 + 34 * (len(rows[:12]) + 2)
im = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(im)
d.rectangle([0, 0, W, 46], fill=(30, 50, 90))
d.text((12, 8), '未知角色标注优先级（规模 × 属性特异度）｜ 内聚度参考：同人 1.43 / 异人 1.23',
       fill=(255, 255, 255), font=F_T)
d.text((12, 26), '自动分组做不到（空间重叠），所以这里给的是"最值得先标的一批"与其入口页码',
       fill=(210, 225, 255), font=F_C)
y = 56
d.text((12, y), '序  模式   张数   特异度  内聚度  首页    属性线索', fill=(30, 50, 90), font=F_C)
y += 30
for i, r in enumerate(rows[:12], 1):
    pg = r['pages'][0] if r['pages'] else 0
    col = (180, 40, 40) if r['coh'] >= 1.30 else (
        (200, 130, 20) if r['coh'] >= 1.20 else (90, 90, 90))
    d.text((12, y), '%2d  %-4s  %4d   %.2f   %.2f   第%-3s页  %s'
           % (i, r['mode'], r['n'], r['spec'], r['coh'], pg,
              '、'.join('%s %.2f' % (t, v) for t, v in r['top'][:3])),
           fill=col, font=F_C)
    y += 34
im.save(os.path.join(OUT, '标注优先级.jpg'), quality=92)
print('\n-> %s/标注优先级.jpg' % OUT)
json.dump(rows, io.open('data/tmp/priority.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
