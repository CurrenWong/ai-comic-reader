# -*- coding: utf-8 -*-
"""panels.jsonl 覆盖了哪些页（找断档）。"""
import io
import json

os = __import__('os')
os.chdir(r'D:\Project\AI_comic_reader')

pages = sorted({int(json.loads(l)['page']) for l in io.open('data/panels.jsonl', encoding='utf-8')})
print('有格数据的页数', len(pages), '范围 %d–%d' % (pages[0], pages[-1]))
# 找连续段
segs, s, prev = [], pages[0], pages[0]
for p in pages[1:]:
    if p == prev + 1:
        prev = p
        continue
    segs.append((s, prev))
    s = prev = p
segs.append((s, prev))
print('连续段：', segs)
