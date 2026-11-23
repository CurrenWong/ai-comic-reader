# -*- coding: utf-8 -*-
"""打印：你确认过的面板里、各人物对应头图的描述 —— 用来找出真正的判别特征。"""
import io
import json
import os
from collections import defaultdict

os.chdir(r'D:\Project\AI_comic_reader')

un = json.load(open('data/user_names.json', encoding='utf-8'))
graph = json.load(open('data/person_graph3.json', encoding='utf-8'))
persons = {p['id']: p for p in graph['persons']}

desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''

by_page = defaultdict(lambda: defaultdict(list))
for fn in os.listdir('chars/temp/heads_v4'):
    if fn.endswith('.jpg'):
        parts = fn[:-4].split('_')
        if len(parts) >= 3:
            by_page[parts[0]][parts[1]].append('chars/temp/heads_v4/' + fn)

for p, v in un.items():
    items = []
    for q in v.get('pids') or []:
        info = persons.get(q, {})
        items += [(f, q) for f in info.get('members', [])]
    items += [(f, '补入') for f in v.get('extra_members') or []]
    print('\n===== %s（确认 %d 格）=====' % (p, len(items)))
    for f, q in items:
        b = os.path.basename(f).lstrip('p').split('_')
        hs = by_page.get(b[0], {}).get(b[1], []) if len(b) >= 2 else []
        if not hs:
            hs = [x for ps in by_page.get(b[0], {}).values() for x in ps][:3]
        for h in hs[:3]:
            print('  %-14s %-6s %s' % (os.path.basename(f), q,
                                     desc_of.get(h, '(无描述)')))
