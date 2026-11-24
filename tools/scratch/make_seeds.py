# -*- coding: utf-8 -*-
"""写种子清单文件：模式 3 里胡须后验 ≥0.5 的那些（干净种子）。"""
import io
import json
import os

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
tags = [r.split(',')[1] for r in io.open(
    r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3\selected_tags.csv',
    encoding='utf-8').read().splitlines()[1:]]
tidx = {t: i for i, t in enumerate(tags)}
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
modes = json.load(io.open('data/tmp/modes.json', encoding='utf-8'))
m3 = [x for x in modes[2]['files'] if x in hidx]
high = [x for x in m3 if P[hidx[x], tidx['mustache']] >= 0.5]
io.open('data/tmp/laozhe_seeds.txt', 'w', encoding='utf-8').write(','.join(high))
print('模式3 %d 张里胡须≥0.5 的 %d 张已写入 data/tmp/laozhe_seeds.txt' % (len(m3), len(high)))
