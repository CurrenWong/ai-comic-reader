# -*- coding: utf-8 -*-
"""按 v3 属性规则修正归属：列出当前归属 vs 规则判定，并应用到 names_k。"""
import io
import json
import os
import shutil
import time

os.chdir(r'D:\Project\AI_comic_reader')

clusters = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}
rows = {r['id']: r for r in json.load(open('data/tmp/auto_labels_v3.json', encoding='utf-8'))}
names = json.load(open('data/names_k.json', encoding='utf-8'))
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))

# 当前归属：簇 → 人
cur = {}
for person, v in names.items():
    for cid in v.get('clusters', []):
        cur[cid] = person

print('当前归属的簇：%d 个' % len(cur))
plan = []
for cid, owner in sorted(cur.items()):
    r = rows.get(cid)
    if not r:
        continue
    new = r['label']
    if new == '其他':
        continue          # 规则说「不是这三人」→ 移除
    if new == owner:
        continue
    plan.append((cid, owner, new, r))

print('\n需修正 %d 个簇：' % len(plan))
for cid, o, n, r in plan:
    print('  %-6s %s → %-4s  发%s 瞳%s 带%.0f%% 耳%.0f%% 紫%.0f%%  %s'
          % (cid, o, n, r['hair'], r['eyes'], r['band'] * 100, r['ear'] * 100,
             r['purple'] * 100, r['summary'][:26]))

# 未归属但规则判定为三人之一的簇 → 新增
add = []
for cid, r in rows.items():
    if cid in cur or r['label'] == '其他' or r.get('named'):
        continue
    add.append((cid, r['label'], r))
print('\n新可归属 %d 个簇：' % len(add))
for cid, lb, r in add:
    print('  %-6s → %-4s  发%s 瞳%s 带%.0f%% 耳%.0f%%  %s'
          % (cid, lb, r['hair'], r['eyes'], r['band'] * 100, r['ear'] * 100,
             r['summary'][:26]))

if '--apply' not in os.sys.argv:
    print('\n（加 --apply 生效）')
    raise SystemExit(0)

bak = 'data/names_k.json.bak-' + time.strftime('%Y%m%d-%H%M%S')
shutil.copy2('data/names_k.json', bak)

# 重建每个人的文件集
newpf = {p: [] for p in pf}
for person, v in names.items():
    newpf[person] = list(v.get('files', []))

for cid, owner, new, r in plan:
    names[owner]['clusters'] = [c for c in names[owner].get('clusters', []) if c != cid]
    if new not in names:
        names[new] = {'clusters': [], 'files': [], 'exclude': []}
    if cid not in names[new]['clusters']:
        names[new]['clusters'].append(cid)
    for f in clusters[cid]['files']:
        if f not in newpf.get(new, []):
            newpf.setdefault(new, []).append(f)

for cid, lb, r in add:
    if lb not in names:
        names[lb] = {'clusters': [], 'files': [], 'exclude': []}
    if cid not in names[lb]['clusters']:
        names[lb]['clusters'].append(cid)
    for f in clusters[cid]['files']:
        if f not in newpf.get(lb, []):
            newpf.setdefault(lb, []).append(f)

# 去重
for p in newpf:
    newpf[p] = list(dict.fromkeys(newpf[p]))

json.dump(names, open('data/names_k.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(newpf, open('data/names_k_files.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n已应用（备份 %s）' % bak)
for p, fs in newpf.items():
    print('  %-4s %4d 张' % (p, len(fs)))
