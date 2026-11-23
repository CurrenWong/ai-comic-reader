# -*- coding: utf-8 -*-
"""按交叉校验结果修正归属（紫瞳单独不足以判玄离——老君 K059 紫瞳也是 100%）。"""
import io
import json
import os
import shutil
import time

os.chdir(r'D:\Project\AI_comic_reader')

clusters = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}
names = json.load(open('data/names_k.json', encoding='utf-8'))
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))

MOVE = {'K009': '无限', 'K072': '无限', 'K077': '无限'}     # 老君 → 无限
DROP = ['K030', 'K060', 'K108']                            # 无限 → 其他（非蓝发）

for cid, person in MOVE.items():
    for pn, v in names.items():
        if cid in v.get('clusters', []):
            v['clusters'] = [c for c in v['clusters'] if c != cid]
            fs = set(clusters[cid]['files'])
            pf[pn] = [f for f in pf.get(pn, []) if f not in fs]
    names.setdefault(person, {'clusters': [], 'files': [], 'exclude': []})
    if cid not in names[person]['clusters']:
        names[person]['clusters'].append(cid)
    for f in clusters[cid]['files']:
        if f not in pf.setdefault(person, []):
            pf[person].append(f)
    print('%s → %s（%d 张）' % (cid, person, len(clusters[cid]['files'])))

for cid in DROP:
    for pn, v in names.items():
        if cid in v.get('clusters', []):
            v['clusters'] = [c for c in v['clusters'] if c != cid]
            fs = set(clusters[cid]['files'])
            pf[pn] = [f for f in pf.get(pn, []) if f not in fs]
            print('%s 从 %s 移除（%d 张，非蓝发）' % (cid, pn, len(clusters[cid]['files'])))

for p in pf:
    pf[p] = list(dict.fromkeys(pf[p]))

bak = 'data/names_k.json.bak3-' + time.strftime('%Y%m%d-%H%M%S')
shutil.copy2('data/names_k.json', bak)
json.dump(names, open('data/names_k.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(pf, open('data/names_k_files.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n最终：')
for p, fs in pf.items():
    print('  %-4s %4d 张' % (p, len(fs)))
print('备份', bak)
