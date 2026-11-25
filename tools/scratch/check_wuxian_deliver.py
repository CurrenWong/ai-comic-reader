# -*- coding: utf-8 -*-
"""无限候选交付物自检：数量、文件存在性、是否与真值表重复。"""
import io
import json
import os

import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
d = json.load(io.open('data/tmp/wuxian_candidates.json', encoding='utf-8'))
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
known = set()
for p in T['person']:
    for e in T['person'][p]['entries']:
        known.add(e['file'])

print('锚点池 %d 个' % len(d['anchors']))
for s in d['anchors']:
    print('   %-42s %s' % (s, '在库' if os.path.exists(s) else '已移入_trash'))

for tag in ['A', 'B']:
    lst = d[tag]
    miss = [x['file'] for x in lst if not os.path.exists(x['file'])]
    dup = [x['file'] for x in lst if x['file'] in known]
    print('\n%s 路 %d 条：缺文件 %d，与真值表重复 %d' % (tag, len(lst), len(miss), len(dup)))
    print('   分数区间 %.3f ~ %.3f，页数 %d 个' %
          (min(x['max'] for x in lst), max(x['max'] for x in lst),
           len(set(x['page'] for x in lst))))
    if dup:
        print('   ⚠️ 重复：', dup)

im = Image.open('data/tmp/wuxian_candidates.jpg')
print('\n印像：data/tmp/wuxian_candidates.jpg %s %d KB' % (im.size, os.path.getsize('data/tmp/wuxian_candidates.jpg') // 1024))
for f in ['docs/无限候选清单.md', 'docs/无限候选目视判定.md']:
    print('%-28s %d 行' % (f, len(io.open(f, encoding='utf-8').read().splitlines())))
print('\n自检完成')
