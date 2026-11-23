# -*- coding: utf-8 -*-
"""按自动分类结果写回命名（排除误判簇）。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

rows = json.load(open('data/tmp/auto_labels.json', encoding='utf-8'))
clusters = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}
names = json.load(open('data/names_k.json', encoding='utf-8'))
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))

SKIP = {'K079'}          # 深棕色高髻，误判为蓝发
plan = {}
for r in rows:
    if r['label'] not in ('无限', '老君', '玄离'):
        continue
    if r['id'] in SKIP:
        continue
    plan.setdefault(r['label'], []).append(r['id'])

print('计划归入：')
for k, v in plan.items():
    print('  %s：%s' % (k, '、'.join(v)))

for person, cids in plan.items():
    cur = pf.setdefault(person, [])
    n0 = len(cur)
    for cid in cids:
        fs = clusters[cid]['files']
        for f in fs:
            if f not in cur:
                cur.append(f)
        names.setdefault(person, {'clusters': [], 'files': [], 'exclude': []})
        if cid not in names[person]['clusters']:
            names[person]['clusters'].append(cid)
    print('  %s：%d → %d 张' % (person, n0, len(cur)))

json.dump(names, open('data/names_k.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(pf, open('data/names_k_files.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n已写入')
