# -*- coding: utf-8 -*-
"""出「真值清理方案」：只算不改，列出每一步改动后的新数字。

三部分：
  A 剔除疑非本人的簇（玄离 K010 老年、K036 绿辫角色）
  B 并入自动候选（候选页里高置信的簇并入四人）
  C 剔除离群图（已标记的张冠李戴 + 无效裁剪）

输出：chars/清理方案.md、data/tmp/cleanup_plan.json（都不写真值表）
"""
import io
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

PEOPLE = ['老君', '无限', '玄离', '清凝']
clusters = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}
names_k = json.load(open('data/names_k.json', encoding='utf-8'))
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))
cands = json.load(open('data/tmp/candidates_v4.json', encoding='utf-8'))['candidates']
outl = json.load(open('data/tmp/outliers_emb.json', encoding='utf-8'))

page_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        page_of.setdefault(h['file'], int(r['page']))

# ---- A 疑非本人的簇（人工判读依据见 docs/FINDINGS 与离群图）
DROP_CLUSTERS = {
    'K010': '玄离（描述「灰白稀疏发、皱纹深」= 老年角色，与玄离不符）',
    'K036': '玄离（描述「青绿长辫、尖耳、绿瞳、斑点」= 另一角色）',
}

cur = {p: set(names_k.get(p, {}).get('clusters', [])) for p in PEOPLE}
cur_files = {p: list(pf.get(p, [])) for p in PEOPLE}

plan = {'drop_clusters': [], 'add_clusters': [], 'drop_files': [], 'before': {}, 'after': {}}


def stat(files):
    pg = {page_of.get(f) for f in files if f in page_of}
    return len(files), len(pg)


for p in PEOPLE:
    plan['before'][p] = {'clusters': len(cur[p]), 'files': len(cur_files[p]),
                         'pages': stat(cur_files[p])[1]}

# ---- A 执行（在内存里演算）
after_clusters = {p: set(cur[p]) for p in PEOPLE}
after_files = {p: list(cur_files[p]) for p in PEOPLE}
for cid, why in DROP_CLUSTERS.items():
    for p in PEOPLE:
        if cid in after_clusters[p]:
            after_clusters[p].discard(cid)
            drop = set(clusters.get(cid, {}).get('files', []))
            after_files[p] = [f for f in after_files[p] if f not in drop]
            plan['drop_clusters'].append({'cluster': cid, 'from': p, 'why': why,
                                          'files': len(drop)})

# ---- B 并入候选（只收「高置信」）
for c in cands:
    if c['conf'] != '高':
        continue
    cid, person = c['id'], c['top']
    if cid in after_clusters.get(person, set()):
        continue
    after_clusters.setdefault(person, set()).add(cid)
    fs = clusters.get(cid, {}).get('files', [])
    after_files.setdefault(person, [])
    for f in fs:
        if f not in after_files[person]:
            after_files[person].append(f)
    plan['add_clusters'].append({'cluster': cid, 'to': person,
                                  'files': len(fs), 'margin': c['margin'],
                                  'desc': c['desc'][:30]})

# ---- C 剔除离群张
for p in PEOPLE:
    for item in outl.get(p, []):
        f = item['file']
        if f in after_files[p]:
            after_files[p].remove(f)
            plan['drop_files'].append({'person': p, 'file': f, 'sim': item['sim'],
                                       'page': item.get('page')})

for p in PEOPLE:
    n, pg = stat(after_files[p])
    plan['after'][p] = {'clusters': len(after_clusters[p]), 'files': n, 'pages': pg}

# ---- 输出
L = []
L.append('# 真值清理方案（只算不改）')
L.append('')
L.append('## 变化总览')
L.append('')
L.append('| 人物 | 簇 前→后 | 头图 前→后 | 页 前→后 |')
L.append('|---|---|---|---|')
for p in PEOPLE:
    b, a = plan['before'][p], plan['after'][p]
    L.append('| %s | %d → %d | %d → %d | %d → %d |'
             % (p, b['clusters'], a['clusters'], b['files'], a['files'],
                b['pages'], a['pages']))
tb = sum(v['files'] for v in plan['before'].values())
ta = sum(v['files'] for v in plan['after'].values())
L.append('| **合计** | | %d → %d | |' % (tb, ta))
L.append('')

L.append('## A 剔除疑非本人的簇（%d 个）' % len(plan['drop_clusters']))
L.append('')
L.append('| 簇号 | 原属 | 张数 | 理由 |')
L.append('|---|---|---|---|')
for d in plan['drop_clusters']:
    L.append('| %s | %s | %d | %s |' % (d['cluster'], d['from'], d['files'], d['why']))
L.append('')

L.append('## B 并入自动候选（高置信 %d 个簇）' % len(plan['add_clusters']))
L.append('')
cnt = Counter(d['to'] for d in plan['add_clusters'])
L.append('按人分：' + '、'.join('%s %d 簇' % (k, v) for k, v in cnt.items()))
L.append('')
L.append('| 簇号 | 归为 | 张数 | 与次选分差 | 描述 |')
L.append('|---|---|---|---|---|')
for d in plan['add_clusters']:
    L.append('| %s | %s | %d | %.3f | %s |'
             % (d['cluster'], d['to'], d['files'], d['margin'], d['desc']))
L.append('')
mid = [c for c in cands if c['conf'] != '高']
L.append('### 未并入（%d 个低/中置信簇，等人工）' % len(mid))
L.append('')
L.append('| 簇号 | 置信 | 首选 | 次选 | 分差 | 描述 |')
L.append('|---|---|---|---|---|---|')
for c in mid:
    L.append('| %s | %s | %s | %s | %.3f | %s |'
             % (c['id'], c['conf'], c['top'], c['second'], c['margin'], c['desc'][:26]))
L.append('')

L.append('## C 剔除离群张（%d 张）' % len(plan['drop_files']))
L.append('')
cc = Counter(d['person'] for d in plan['drop_files'])
L.append('按人分：' + '、'.join('%s %d 张' % (k, v) for k, v in cc.items()))
L.append('')
L.append('> 这些是 CLIP 簇内离群检测挑出来的，多数是「张冠李戴」（如无限 p897 实为老君）'
         '或无效裁剪（气泡、眼睛特写、远景）。清单在 chars/剔除核对页.html。')
L.append('')

io.open('chars/清理方案.md', 'w', encoding='utf-8').write('\n'.join(L))
json.dump(plan, open('data/tmp/cleanup_plan.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

print('生成 chars/清理方案.md')
for p in PEOPLE:
    b, a = plan['before'][p], plan['after'][p]
    print('  %-4s 簇 %2d→%2d  张 %3d→%3d  页 %3d→%3d'
          % (p, b['clusters'], a['clusters'], b['files'], a['files'],
             b['pages'], a['pages']))
print('  A 剔簇 %d  B 并入 %d  C 剔图 %d'
      % (len(plan['drop_clusters']), len(plan['add_clusters']),
         len(plan['drop_files'])))
