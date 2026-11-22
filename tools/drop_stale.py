# -*- coding: utf-8 -*-
"""删除口径过期的记录，便于重跑。"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'data', 'pages.vlm.jsonl')
STALE = json.load(open(os.path.join(ROOT, 'data', 'stale_pages.json'), encoding='utf-8'))
st = set(STALE)

rows = [json.loads(l) for l in open(P, encoding='utf-8')]
keep = [r for r in rows if r['file'] not in st]
with open(P, 'w', encoding='utf-8') as f:
    for r in keep:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('删除 %d 条，保留 %d 条' % (len(rows) - len(keep), len(keep)))
for f in STALE:
    print('  待重跑', f)
