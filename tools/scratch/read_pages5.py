# -*- coding: utf-8 -*-
"""读 data/tmp/pages5.json，抽取五页结果的真实数字（供文章用）。"""
import json
import os
from collections import Counter

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

d = json.load(open('data/tmp/pages5.json', encoding='utf-8'))
print('顶层键：', list(d.keys())[:20])
for k, v in d.items():
    if isinstance(v, list):
        print('  %-22s list[%d]' % (k, len(v)))
    elif isinstance(v, dict):
        print('  %-22s dict{%s}' % (k, list(v.keys())[:8]))
    else:
        print('  %-22s %r' % (k, v))

print('\n=== 逐页明细 ===')
pages = d.get('pages') or d.get('results') or []
print('pages 容器类型:', type(pages), len(pages) if hasattr(pages, '__len__') else '')
if isinstance(pages, list) and pages:
    p0 = pages[0]
    print('第一项键：', list(p0.keys()))
    for p in pages:
        print('  ', {k: (len(v) if isinstance(v, (list, dict)) else v)
                     for k, v in p.items() if not isinstance(v, (list, dict)) or len(str(v)) < 80})

print('\n=== 页面级统计汇总 ===')
tot = Counter()
for p in pages:
    for k, v in p.items():
        if isinstance(v, list):
            tot[k] += len(v)
for k, v in tot.items():
    print('   %-24s %d' % (k, v))

print('\n=== 身份分布 ===')
ids = Counter()
heads = 0
for p in pages:
    for key in ('persons', 'people', 'characters'):
        for it in p.get(key, []) or []:
            if isinstance(it, dict):
                ident = it.get('identity') or it.get('char') or it.get('name') or ''
                if ident:
                    ids[str(ident)] += 1
print('  ', dict(ids))
