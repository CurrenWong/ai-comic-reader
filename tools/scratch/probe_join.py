# -*- coding: utf-8 -*-
"""按文件名匹配 ocr.jsonl 里的五条目标页，检查台词原文能否 join 上。"""
import io
import json
import os

R = r'D:\Project\AI_comic_reader'
B = os.path.join(R, 'data', 'tmp', 'interp5c')
want = {48: 'p0048.jpg', 236: 'p0236.jpg', 718: 'p0718.jpg', 875: 'p0875.jpg', 957: 'p0957.jpg'}
found = {}
with io.open(os.path.join(R, 'data', 'ocr.jsonl'), encoding='utf-8') as f:
    for l in f:
        try:
            d = json.loads(l)
        except Exception:
            continue
        fl = d.get('file', '')
        for pg, base in want.items():
            if fl.endswith(base):
                found[pg] = d
for pg in sorted(want):
    d = found.get(pg)
    if not d:
        print('page %d -> OCR **未找到**' % pg)
        continue
    ls = d.get('lines', [])
    print('page %d -> %s | lines=%d | 字段=%s' % (pg, d['file'], len(ls), list(d.keys())))
    for i, x in enumerate(ls[:3], 1):
        print('    [%d] %s (conf %s)' % (i, x.get('text'), x.get('conf')))

c = json.load(io.open(os.path.join(B, 'c_layer.json'), encoding='utf-8'))
print('\n--- join 覆盖 ---')
tot = hit = 0
for pk, pv in c.items():
    pg = int(pk)
    ls = found.get(pg, {}).get('lines', [])
    n = len(ls)
    ok = 0
    for l in pv.get('lines', []):
        tot += 1
        idx = l['no']
        if 1 <= idx <= n and ls[idx - 1].get('text'):
            ok += 1
    hit += ok
    print('  p%s: C层 %d 行 → 原文接上 %d 行 (OCR 该页 %d 行)' % (pk, len(pv.get('lines', [])), ok, n))
print('合计 %d/%d = %.1f%%' % (hit, tot, 100.0 * hit / max(tot, 1)))
