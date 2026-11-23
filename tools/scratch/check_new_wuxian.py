# -*- coding: utf-8 -*-
"""核对两组点名文件在 heads_v4 里的存在情况。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

EARLY = ['p0228_1_1', 'p0230_2_1', 'p0219_1_1', 'p0220_4_1', 'p0514_2_1',
         'p0512_5_1', 'p0514_4_1', 'p0542_2_1', 'p0542_5_1', 'p0513_5_1']
NEW = ['0708_4_1', '0708_5_1', '0707_5_1', '0748_5_1', '0750_4_1',
       '0749_5_2', '0785_5_1', '0960_2_1', '0540_1_1', '0964_4_1']

desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

H4 = 'chars/temp/heads_v4/'
CH = 'chars/heads/'

print('=== 先前那组（chars/heads 命名）是否在 heads_v4 里 ===')
for n in EARLY:
    stem = n.lstrip('p')
    p4 = H4 + stem + '.jpg'
    pch = CH + n + '.jpg'
    in4 = os.path.exists(p4)
    inch = os.path.exists(pch)
    d = desc_of.get(p4, '')
    pg = page_of.get(p4)
    print('  %-12s heads_v4=%-5s chars/heads=%-5s  %-5s %s'
          % (n, in4, inch, 'p%s' % pg if pg else '?', d[:40]))

print('\n=== 新给的这组 ===')
for n in NEW:
    p4 = H4 + n + '.jpg'
    in4 = os.path.exists(p4)
    d = desc_of.get(p4, '')
    pg = page_of.get(p4)
    print('  %-12s heads_v4=%-5s  %-5s %s'
          % (n, in4, 'p%s' % pg if pg else '?', d[:44]))
