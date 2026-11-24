# -*- coding: utf-8 -*-
"""属性分层：未知池子里每个头图取"最突出的特异性标签"，按该属性分组 → 按张数排序。

这是目前唯一可靠的"优先级"来源：属性是你能用眼睛一眼核对的东西，
而且不依赖"能不能把同一个人聚在一起"。
"""
import io
import json
import os
from collections import Counter

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    tag_ids.append(r.split(',')[1])
tidx = {t: i for i, t in enumerate(tag_ids)}
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = os.path.basename(en['file'].replace('\\', '/'))
        if k in hidx:
            who[k] = p
pool = [x for x in json.load(io.open('data/tmp/new_char_candidates.json',
                                     encoding='utf-8')) if x not in who]

# 特异性属性（能靠眼睛核对、且不是人人都有的）
ATTR = ['beard', 'mustache', 'colored_skin', 'dark_skin', 'earring', 'animal_ears',
        'cat_ears', 'fox_ears', 'fangs', 'hat', 'glasses', 'hair_bun', 'ponytail',
        'braid', 'twintails', 'headband', 'hair_ribbon', 'hair_bow', 'horns', 'wings',
        'eyepatch', 'scar', 'facepaint', 'mask', 'hood', 'cape', 'armor', 'kimono',
        'chinese_clothes', 'japanese_clothes', 'grey_hair', 'white_hair', 'blonde_hair',
        'red_hair', 'green_hair', 'blue_hair', 'purple_hair', 'pink_hair', 'bald',
        'short_hair', 'long_hair', 'very_long_hair', 'curly_hair', 'wavy_hair',
        'hair_between_eyes', 'ahoge', 'forehead', 'sweatdrop', 'closed_eyes',
        'one_eye_closed', 'male_focus', 'mature_male', 'old_man', 'young_man']
ATTR = [a for a in ATTR if a in tidx]
print('可用属性 %d 个' % len(ATTR))

# 池子里各属性的平均后验
pi = [hidx[x] for x in pool]
sub = P[pi]
mean = {a: float(sub[:, tidx[a]].mean()) for a in ATTR}
print('\n池子内属性平均后验 top20：')
for a, v in sorted(mean.items(), key=lambda z: -z[1])[:20]:
    print('  %-18s %.3f' % (a, v))

# 每人取"最突出的特异性属性"（后验 ≥0.35 才算）
THR = 0.35
groups = Counter()
assign = {}
for k, x in enumerate(pool):
    cands = [(a, float(sub[k, tidx[a]])) for a in ATTR
             if float(sub[k, tidx[a]]) >= THR]
    if not cands:
        assign[x] = '无明显特异性属性'
        continue
    cands.sort(key=lambda z: -z[1])
    assign[x] = cands[0][0]
    groups[cands[0][0]] += 1
    for a, _ in cands[1:3]:
        groups['(兼) ' + a] += 1
print('\n=== 按"最突出属性"分组（张数排序）===')
top = [(g, n) for g, n in groups.most_common(25)]
for g, n in top:
    print('  %-24s %4d 张' % (g, n))
json.dump({'attr_mean': mean, 'groups': dict(groups), 'assign': assign},
          io.open('data/tmp/attr_groups.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/attr_groups.json')
