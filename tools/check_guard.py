# -*- coding: utf-8 -*-
"""检查名字校验结果。"""
import json
from collections import Counter

rows = [json.loads(l) for l in open('data/panels.jsonl', encoding='utf-8')]
c = Counter()
hints = []
for r in rows:
    for pn in r['panels']:
        for ch in pn.get('chars') or []:
            c[ch.get('name_source')] += 1
            if ch.get('name_hint'):
                hints.append((r['page'], ch['name_hint'], ch.get('name_reject')))
print('name_source 分布:', dict(c))
print('被弃用:', len(hints))
for h in hints[:10]:
    print('  ', h)
