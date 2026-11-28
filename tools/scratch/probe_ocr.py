# -*- coding: utf-8 -*-
"""验证 c_layer.lines 的行号能否 join 到 data/ocr.jsonl 的台词原文。"""
import io
import json
import os

R = r'D:\Project\AI_comic_reader'
B = os.path.join(R, 'data', 'tmp', 'interp5c')
p = os.path.join(R, 'data', 'ocr.jsonl')
print('ocr.jsonl 大小 %.1f MB' % (os.path.getsize(p) / 1048576))
with io.open(p, encoding='utf-8') as f:
    head = [next(f) for _ in range(3)]
for i, l in enumerate(head):
    d = json.loads(l)
    print('\n第%d行 顶层键: %s' % (i, list(d.keys())))
    for k, v in list(d.items())[:8]:
        s = json.dumps(v, ensure_ascii=False)[:220]
        print('   %-14s %s' % (k, s))
