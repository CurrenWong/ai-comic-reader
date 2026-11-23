# -*- coding: utf-8 -*-
"""查三个模型的嵌入覆盖了多少张 heads_v4 头图，以及 SigLIP 嵌入分布。"""
import glob
import io
import json
import os

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')

all_heads = sorted(os.path.basename(p) for p in glob.glob('chars/temp/heads_v4/*.jpg'))
print('heads_v4 文件数：%d' % len(all_heads))

for tag in ['siglipbasepatch16224', 'clipvitbasepatch32', 'dinov2small']:
    b = 'data/tmp/emb_%s' % tag
    if not os.path.exists(b + '.npy'):
        print('%-20s 缺' % tag)
        continue
    e = np.load(b + '.npy')
    f = json.load(io.open(b + '.json', encoding='utf-8'))
    h4 = [x for x in f if x.startswith('chars/temp/heads_v4/')]
    got = {os.path.basename(x) for x in h4}
    miss = [h for h in all_heads if h not in got]
    print('%-20s 嵌入 %5d 条（heads_v4 %5d）  shape=%s  缺 %d 张'
          % (tag, len(f), len(h4), e.shape, len(miss)))
    if miss[:5]:
        print('   缺的前 5 张：%s' % miss[:5])
