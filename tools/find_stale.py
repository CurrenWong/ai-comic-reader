# -*- coding: utf-8 -*-
"""找出口径过期的页（chars 缺少 appearance 字段），并清理出待重跑清单。"""
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'data', 'pages.vlm.jsonl')

rows = [json.loads(l) for l in open(P, encoding='utf-8')]
bad = []
for r in rows:
    miss = 0
    tot = 0
    for pn in (r['vlm'].get('panels') or []):
        for c in (pn.get('chars') or []):
            tot += 1
            if not (c.get('appearance') or '').strip():
                miss += 1
    if tot and miss / tot > 0.5:
        bad.append((r['file'], tot, miss))

print('总记录 %d ｜ 口径过期 %d' % (len(rows), len(bad)))
ch = Counter(os.path.basename(os.path.dirname(f)) for f, _, _ in bad)
for k, v in ch.most_common():
    print('  %-28s %d 页' % (k, v))
json.dump([f for f, _, _ in bad], open(os.path.join(ROOT, 'data', 'stale_pages.json'), 'w',
                                        encoding='utf-8'), ensure_ascii=False, indent=1)
