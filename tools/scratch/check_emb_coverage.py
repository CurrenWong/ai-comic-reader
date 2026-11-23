# -*- coding: utf-8 -*-
"""检查三个模型的嵌入库覆盖哪些文件；给 chars/heads 里的 10 张补算嵌入。"""
import json
import os
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')

for name, base in [('CLIP', 'data/tmp/emb_clipvitbasepatch32'),
                   ('DINOv2', 'data/tmp/emb_dinov2small'),
                   ('SigLIP', 'data/tmp/emb_siglipbasepatch16224')]:
    files = json.load(open(base + '.json', encoding='utf-8'))
    dirs = Counter(os.path.dirname(f) for f in files)
    print('%-8s 覆盖 %d 张：%s' % (name, len(files), dict(dirs)))
    print('         样例：%s' % files[0])
