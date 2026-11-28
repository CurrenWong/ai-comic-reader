# -*- coding: utf-8 -*-
"""看 c_layer 单条 line/people/d_layer 的完整字段，并找台词原文的来源。"""
import glob
import io
import json
import os

B = r'D:\Project\AI_comic_reader\data\tmp\interp5c'
c = json.load(io.open(os.path.join(B, 'c_layer.json'), encoding='utf-8'))
d = json.load(io.open(os.path.join(B, 'd_layer.json'), encoding='utf-8'))
p48 = c['48']
print('--- p48 lines 前 4 条完整字段 ---')
for l in p48['lines'][:4]:
    print(json.dumps(l, ensure_ascii=False))
print('\n--- p48 people 前 3 条完整字段 ---')
for p in p48['people'][:3]:
    print(json.dumps(p, ensure_ascii=False))
print('\n--- p48 events 全部 ---')
for e in p48.get('events', []):
    print(json.dumps(e, ensure_ascii=False))
print('\n--- d_layer 前 3 条 ---')
for r in d[:3]:
    print(json.dumps(r, ensure_ascii=False))
print('\n--- 各页 lines 总数 / 带 text 字段的数量 ---')
for pk, pv in c.items():
    ls = pv.get('lines', [])
    wt = sum(1 for l in ls if 'text' in l)
    print('  p%s lines=%d 带text=%d people=%d' % (pk, len(ls), wt, len(pv.get('people', []))))
print('\n--- 仓库里可能的 B 层台词文件 ---')
for pat in ['data/tmp/*b_layer*', 'data/tmp/**/b_layer*', 'data/ocr*', 'data/tmp/*ocr*']:
    for f in glob.glob(os.path.join(r'D:\Project\AI_comic_reader', pat), recursive=True)[:10]:
        print('  ', f)
