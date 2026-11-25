# -*- coding: utf-8 -*-
"""补记：把 B 路里用户判定「非无限」的 13 张记入 excluded_by_user（不再复审）。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
TP = 'data/truth_final.json'
T = json.load(io.open(TP, encoding='utf-8'))
C = json.load(io.open('data/tmp/wuxian_candidates.json', encoding='utf-8'))

B_WUXIAN = {5, 7, 8, 13, 17, 18, 19}
owner = set()
for p, v in T['person'].items():
    for f in v['files']:
        owner.add(f)

ex = T.get('excluded_by_user', [])
if isinstance(ex, dict):
    for k, v in list(ex.items()):
        if isinstance(v, list):
            ex[k] = v
    ex = ex.get('files', [])
existing = {x['file'] if isinstance(x, dict) else x for x in ex}
added = []
for i, x in enumerate(C['B'], 1):
    if i in B_WUXIAN:
        continue
    f = x['file']
    if f in owner or f in existing:
        continue
    ex.append({'file': f, 'page': int(os.path.basename(f).split('_')[0]),
               'reason': '用户判定：非五人中任何一人（候选检索 B 路复核，%s）'
                         % ('B%d' % i)})
    added.append('B%d %s' % (i, os.path.basename(f)))
T['excluded_by_user'] = ex
json.dump(T, io.open(TP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('excluded_by_user 记入 %d 张：' % len(added))
for a in added:
    print('  ', a)
print('excluded_by_user 现有条目：%d' % len(ex))
