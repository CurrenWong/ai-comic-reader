# -*- coding: utf-8 -*-
"""列出尚未命名、出场最多的人物，附上他们页面里的台词线索，供挑下一个标的。"""
import sys
import json
import os
from collections import Counter


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

G = json.load(open(os.path.join(ROOT, 'data', 'person_graph3.json'), encoding='utf-8'))
ROWS = [json.loads(l) for l in open(os.path.join(ROOT, 'data', 'panels.jsonl'), encoding='utf-8')]
UN = json.load(open(os.path.join(ROOT, 'data', 'user_names.json'), encoding='utf-8'))

named_ids = {p for v in UN.values() for p in v.get('pids') or []}
named_ids.add('Q03')   # 群像

# pid → 台词（该人物出现的格）
dlg = {}
for r in ROWS:
    for pn in r['panels']:
        ids = (pn.get('persons') or [])
        t = (pn.get('dialogue') or '').strip()
        if not t:
            continue
        for pid in ids:
            dlg.setdefault(pid, []).append(t)

rows = []
for p in G['persons']:
    if p['id'] in named_ids:
        continue
    rows.append((len(p['pages']), p['id'], p['rep_desc'], p['pages'],
                 Counter(dlg.get(p['id'], [])).most_common(3)))
rows.sort(reverse=True)

print('未命名人物前 16 位：')
for n, pid, desc, pages, lines in rows[:16]:
    print('\n%s  %d页  %s' % (pid, n, (desc or '')[:50]))
    print('   页:', pages[:10])
    for t, c in lines:
        print('   台词.x%d「%s」' % (c, t[:34]))
