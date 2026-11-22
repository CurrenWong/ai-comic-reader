# -*- coding: utf-8 -*-
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

g = json.load(open('data/chars/gallery.json', encoding='utf-8'))
print('gallery.json 类型', type(g).__name__, '条数', len(g))
k = list(g)[0] if isinstance(g, dict) else 0
print('样例 key:', k)
print('样例值:', json.dumps(g[k] if isinstance(g, dict) else g[0], ensure_ascii=False)[:400])

print('\nfinal_persons.json:')
print(json.dumps(json.load(open('data/final_persons.json', encoding='utf-8')), ensure_ascii=False)[:600])

print('\nperson_graph3 单条全字段:')
p = json.load(open('data/person_graph3.json', encoding='utf-8'))['persons'][0]
print({kk: (str(vv)[:80]) for kk, vv in p.items()})
