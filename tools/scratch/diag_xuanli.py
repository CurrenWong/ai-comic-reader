# -*- coding: utf-8 -*-
"""诊断：为什么玄离（尖耳）一条都没命中。"""
import io
import json
import os

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''

HEAD_DIR = 'chars/temp/heads_v4'
files = sorted(HEAD_DIR + '/' + f for f in os.listdir(HEAD_DIR) if f.endswith('.jpg'))
ear = [f for f in files if '尖耳' in (desc_of.get(f) or '') or '兽耳' in (desc_of.get(f) or '')]
print('含尖耳/兽耳的头图 %d 张' % len(ear))
BAD = ['模糊', '仅展示', '文字', '气泡', '头发顶部', '背影', '后脑', '无法辨认',
       '不清', '只见', '局部', '被遮挡', '发顶']
for f in ear[:25]:
    d = desc_of.get(f, '')
    with Image.open(f) as im:
        sz = im.size
    bad = [k for k in BAD if k in d]
    print('  %-34s %-8s %-30s %s' % (os.path.basename(f), str(sz), d[:28],
                                     ('排除:' + ','.join(bad)) if bad else
                                     ('太小' if min(sz) < 90 else 'OK')))
