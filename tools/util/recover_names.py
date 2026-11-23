# -*- coding: utf-8 -*-
"""恢复 names_k / names_k_files：从备份重建，并正确处理「旧编号簇」。

旧编号 K02/K06/K07/K09... 来自 data/tmp/clusters_full.json（旧聚类），
新编号来自 data/tmp/clusters_v2.json。两套都要能取到文件。
"""
import glob
import io
import json
import os
import shutil
import time

os.chdir(r'D:\Project\AI_comic_reader')

bk = sorted(glob.glob('data/names_k.json.bak-*'))[-1]
names = json.load(open(bk, encoding='utf-8'))
old = {c['id']: c for c in json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))}
new = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}

pf = {}
for person, v in names.items():
    fs = []
    for cid in v.get('clusters', []):
        src = old.get(cid) or new.get(cid)
        if src:
            fs += src['files']
    fs += v.get('files', [])
    ex = set(v.get('exclude', []))
    pf[person] = [f for f in dict.fromkeys(fs) if f not in ex]

print('恢复后：')
for p, fs in pf.items():
    print('  %-4s %4d 张' % (p, len(fs)))

# 再把新规则判定的 7 个簇加进去（增量，不覆盖）
rows = {r['id']: r for r in json.load(open('data/tmp/auto_labels_v3.json', encoding='utf-8'))}
ADD = {'K005': '无限', 'K009': '老君', 'K039': '无限', 'K057': '无限',
       'K072': '老君', 'K077': '老君', 'K099': '无限'}
for cid, person in ADD.items():
    if cid not in new:
        continue
    names.setdefault(person, {'clusters': [], 'files': [], 'exclude': []})
    if cid not in names[person]['clusters']:
        names[person]['clusters'].append(cid)
    for f in new[cid]['files']:
        if f not in pf[person]:
            pf[person].append(f)

# 老君：K009 之前被旧规则判为无限，如今按属性判为老君 —— 若无限里含其文件则移出
for cid, person in ADD.items():
    for other in pf:
        if other == person:
            continue
        moved = set(new[cid]['files']) & set(pf[other])
        if moved and other == '无限':
            pf[other] = [f for f in pf[other] if f not in moved]

bak2 = 'data/names_k.json.bak2-' + time.strftime('%Y%m%d-%H%M%S')
shutil.copy2('data/names_k.json', bak2)
json.dump(names, open('data/names_k.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(pf, open('data/names_k_files.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('\n最终：')
for p, fs in pf.items():
    print('  %-4s %4d 张' % (p, len(fs)))
