# -*- coding: utf-8 -*-
"""统计：全书哪些页还没有页面结构化（pages.vlm.jsonl）。"""
import io
import json

os = __import__('os')
os.chdir(r'D:\Project\AI_comic_reader')

idx = json.load(open('data/index.json', encoding='utf-8'))['entries']
have = set()
for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    have.add(json.loads(line)['file'])

miss = [e for e in idx if e['file'] not in have]
print('全书 %d 页，已结构化 %d，缺 %d' % (len(idx), len(have), len(miss)))

from collections import Counter
c = Counter((e['vol'], e['chapter']) for e in miss)
print('\n缺的章节（前 25）：')
for (v, ch), n in c.most_common(25):
    print('  卷%d  %-14s %3d 页' % (v, ch[:14], n))
print('\n共 %d 个章节有待补' % len(c))
