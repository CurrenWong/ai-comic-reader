# -*- coding: utf-8 -*-
"""列出所有名字的页号表，核对那串页号（399/400/469/498/585/588/589/735/884/888）属于谁。"""
import io
import json

TARGET = [399, 400, 469, 498, 585, 588, 589, 735, 884, 888]
for p in ['data/tmp/name_locations.json', 'data/tmp/name_locations_ocr.json']:
    j = json.load(io.open(p, encoding='utf-8'))
    print('==== %s' % p)
    rows = []
    for k, v in j.items():
        pgs = sorted(set(v.get('pages', [])))
        n = len(set(pgs) & set(TARGET))
        rows.append((n, k, len(pgs), pgs[:6]))
    for n, k, cnt, head in sorted(rows, reverse=True)[:12]:
        print('  %-8s 共%2d页 与目标串重合 %2d  %s…' % (k, cnt, n, head))
