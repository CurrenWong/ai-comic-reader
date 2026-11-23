# -*- coding: utf-8 -*-
"""核查：文本层说「小清凝=蓝发尖耳」，而表里清凝=黑短发蓝眼？谁对？"""
import io
import json
import os
import re
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')

pan = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8') if l.strip()]
pan_by = {p.get('page'): p for p in pan}

print('=== 提到「小清凝」的页摘要（前 12 条）===')
n = 0
for p in sorted(pan_by):
    s = str(pan_by[p].get('page_summary') or '')
    if '小清凝' in s:
        print('  p%-5d %s' % (p, s[:230]))
        n += 1
        if n >= 12:
            break

print('\n=== 页 75 / 90 的原始摘要 ===')
for pg in (75, 90):
    print('  p%d：%s' % (pg, str(pan_by.get(pg, {}).get('page_summary'))[:400]))

# 表里清凝（簇1294 那批）的描述里，发色/耳朵怎么说
desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file'].replace('\\', '/')] = h.get('desc') or ''

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
for who in ['清凝', '玄离']:
    fs = [e['file'] for e in final['person'][who]['entries']
          if e['file'].startswith('chars/temp/heads_v4/')]
    c = Counter()
    for f in fs:
        d = desc_of.get(f, '')
        for w in ['黑发', '黑色', '短发', '齐肩', '蓝发', '深蓝', '蓝色', '尖耳',
                  '圆脸', '绿', '蓝瞳', '耳']:
            if w in d:
                c[w] += 1
    print('\n%s（%d 张）描述关键词：%s' % (who, len(fs), dict(c.most_common(10))))
    for f in fs[:3]:
        print('    例：%s → %s' % (os.path.basename(f), desc_of.get(f, '')[:90]))
