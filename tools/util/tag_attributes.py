# -*- coding: utf-8 -*-
"""从全库 EVA02 特征直接算 Danbooru 标签后验（tagger 头是线性层 → 不用重跑模型）。

然后用用户确认的 159 张做验证：标签能不能把四个人分开？
如果能 → 得到一套「可解释的规则」（有额带/眼色/尖耳/发色…），而不是黑盒相似度。
"""
import io
import json
import os
from collections import defaultdict

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'

# ---- 1. 标签表 ----
tags = []
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    p = r.split(',')
    tags.append((p[1], int(p[2]), int(p[3])))     # 名字, 类别, 训练图数
tidx = {t[0]: i for i, t in enumerate(tags)}
print('标签 %d 个' % len(tags))

# ---- 2. 取 tagger 的线性头 ----
from safetensors.torch import load_file
sd = load_file(os.path.join(TAGGER, 'model.safetensors'))
W = sd['head.weight'].numpy().astype('float32')
B = sd['head.bias'].numpy().astype('float32')
print('头权重', W.shape)

# ---- 3. 全库特征 → logits → 后验 ----
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
eidx = {k: i for i, k in enumerate(ef)}
F = np.load('data/tmp/emb_eva02_r224.npy')
Fe = np.array([F[eidx[h]] for h in heads])
LOG = Fe @ W.T + B
P = 1 / (1 + np.exp(-LOG))
np.save('data/tmp/tag_prob_r224.npy', P.astype('float16'))
print('全库标签后验 %s' % (P.shape,))

# ---- 4. 候选特征标签 ----
CAND = ['headband', 'hair_bow', 'hair_ribbon', 'hat', 'pointed_ears', 'animal_ears',
        'cat_ears', 'mustache', 'beard', 'black_hair', 'dark_blue_hair', 'blue_hair',
        'purple_hair', 'brown_hair', 'grey_hair', 'white_hair', 'blond_hair',
        'blue_eyes', 'green_eyes', 'purple_eyes', 'red_eyes', 'brown_eyes',
        'amber_eyes', 'yellow_eyes', 'grey_eyes', 'long_hair', 'short_hair',
        'bob_cut', 'ponytail', 'earring', 'fangs', 'pointed_ears']
avail = [c for c in CAND if c in tidx]
print('\n可用的候选标签 %d 个: %s' % (len(avail), avail))

# ---- 5. 在用户已确认的 159 张上验证分离度 ----
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[os.path.basename(en['file'].replace('\\', '/'))] = p
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
lab = [(hidx[f], who[f]) for f in who if f in hidx]
print('\n验证样本 %d 张' % len(lab))
rows = []
for c in avail:
    j = tidx[c]
    vals = {p: float(P[[i for i, q in lab if q == p], j].mean()) for p in PEOPLE}
    spread = max(vals.values()) - min(vals.values())
    rows.append((c, vals, spread))
rows.sort(key=lambda r: -r[2])
print('\n%-16s %s   分离度' % ('标签', '  '.join('%-8s' % p for p in PEOPLE)))
for c, vals, spread in rows[:22]:
    print('%-16s %s  %.3f' % (c, '  '.join('%-8.3f' % vals[p] for p in PEOPLE), spread))
json.dump({'avail': avail,
           'rows': [{'tag': c, 'vals': v, 'spread': s} for c, v, s in rows]},
          io.open('data/tmp/tag_separation.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
