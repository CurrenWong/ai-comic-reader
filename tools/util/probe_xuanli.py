# -*- coding: utf-8 -*-
"""查玄离/郑先生在数据里的痕迹：user_names、named_*.json、rule_*.json、heads。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

names = json.load(open('data/user_names.json', encoding='utf-8'))
for n in ('玄离', '郑先生', '清凝'):
    print(n, '->', json.dumps(names.get(n), ensure_ascii=False)[:300], '\n')

for f in sorted(os.listdir('data')):
    if f.startswith(('named_', 'rule_')) and f.endswith('.json'):
        d = json.load(open(os.path.join('data', f), encoding='utf-8'))
        if isinstance(d, list):
            print('%-22s list %d 条，样例 %s' % (f, len(d), json.dumps(d[0], ensure_ascii=False)[:160]))
        else:
            print('%-22s dict keys %s' % (f, list(d)[:6]))

# 玄离在哪些页有人头裁图
want = set()
nd = json.load(open('data/named_玄离.json', encoding='utf-8')) if os.path.exists('data/named_玄离.json') else None
print('\nnamed_玄离 类型', type(nd).__name__)
if isinstance(nd, dict):
    print('  keys:', list(nd)[:8])
