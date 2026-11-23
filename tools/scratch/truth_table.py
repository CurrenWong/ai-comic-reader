# -*- coding: utf-8 -*-
"""出「人物真值表」：当前系统认定的人物 ↔ 簇 ↔ 文件 ↔ 页 的完整对照。

输出：
  chars/人物真值表.md    人看的（每人一节：簇号/张数/页码/样例）
  chars/人物真值表.csv    机器读的（每簇一行）
  data/tmp/truth_table.json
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

page_of, desc_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        page_of.setdefault(h['file'], int(r['page']))
        desc_of.setdefault(h['file'], h.get('desc') or '')

# 簇 → 文件/页
cinfo = {}
for cid, c in clusters.items():
    fs = c['files']
    pg = sorted({page_of.get(f) for f in fs if f in page_of})
    cinfo[cid] = {'n': len(fs), 'pages': pg, 'files': fs,
                  'desc': (c.get('descs') or [''])[0]}

# 人物 → 簇（以 names_k 为准）+ 文件（以 names_k_files 为准）
rows = []
person_of_cluster = {}
for p in PEOPLE:
    for cid in names_k.get(p, {}).get('clusters', []):
        person_of_cluster.setdefault(cid, []).append(p)

# 未命名的簇 = 全部簇里没有归到任何人的
assigned = set(person_of_cluster)
unassigned = []
for cid, c in clusters.items():
    if c['n'] < 6:
        continue
    fs = [f for f in c['files']]
    if not fs:
        continue
    if cid in assigned:
        continue
    # 文件是否已被某人占用
    owners = set()
    for p in PEOPLE:
        owners |= set(pf.get(p, []))
    fs2 = [f for f in fs if f not in owners]
    if len(fs2) >= 6:
        unassigned.append(cid)

lines = []
lines.append('# 人物真值表')
lines.append('')
lines.append('> 由 `data/names_k.json`（簇归属）与 `data/names_k_files.json`（文件归属）生成。')
lines.append('> 「未命名」= 簇里张数≥6、且还没有归到四人中任何一位的簇。')
lines.append('')
lines.append('## 汇总')
lines.append('')
lines.append('| 人物 | 簇数 | 头图数 | 覆盖页数 | 页码范围 |')
lines.append('|---|---|---|---|---|')
tot_c = tot_f = 0
for p in PEOPLE:
    fs = pf.get(p, [])
    pg = sorted({page_of.get(f) for f in fs if f in page_of})
    cids = names_k.get(p, {}).get('clusters', [])
    tot_c += len(cids)
    tot_f += len(fs)
    rng = ('p%d–p%d' % (pg[0], pg[-1])) if pg else '—'
    lines.append('| %s | %d | %d | %d | %s |' % (p, len(cids), len(fs), len(pg), rng))
uf = sum(cinfo[c]['n'] for c in unassigned)
upg = len({pg for c in unassigned for pg in cinfo[c]['pages']})
lines.append('| **未命名** | %d | %d | %d | — |' % (len(unassigned), uf, upg))
lines.append('| 合计 | %d | %d | | |' % (tot_c + len(unassigned), tot_f + uf))
lines.append('')

for p in PEOPLE:
    cids = names_k.get(p, {}).get('clusters', [])
    fs = pf.get(p, [])
    pg = sorted({page_of.get(f) for f in fs if f in page_of})
    lines.append('## %s' % p)
    lines.append('')
    lines.append('- 簇（%d 个）：%s' % (len(cids), '、'.join(cids) if cids else '—'))
    lines.append('- 头图 %d 张，覆盖 %d 页（p%d–p%d）'
                 % (len(fs), len(pg), pg[0], pg[-1]) if pg else '- 头图 0 张')
    lines.append('')
    lines.append('| 簇号 | 张数 | 页数 | 页码 | 描述 |')
    lines.append('|---|---|---|---|---|')
    for cid in cids:
        ci = cinfo.get(cid)
        if not ci:
            lines.append('| %s | — | — | — | **该簇号在当前簇表里不存在** |' % cid)
            continue
        pages = ' '.join('p%d' % x for x in ci['pages'][:18])
        if len(ci['pages']) > 18:
            pages += ' …'
        lines.append('| %s | %d | %d | %s | %s |'
                     % (cid, ci['n'], len(ci['pages']), pages, ci['desc'][:36]))
    lines.append('')

lines.append('## 未命名簇')
lines.append('')
lines.append('| 簇号 | 张数 | 页数 | 页码 | 描述 |')
lines.append('|---|---|---|---|---|')
for cid in sorted(unassigned):
    ci = cinfo[cid]
    pages = ' '.join('p%d' % x for x in ci['pages'][:14])
    if len(ci['pages']) > 14:
        pages += ' …'
    lines.append('| %s | %d | %d | %s | %s |'
                 % (cid, ci['n'], len(ci['pages']), pages, ci['desc'][:36]))
lines.append('')

io.open('chars/人物真值表.md', 'w', encoding='utf-8').write('\n'.join(lines))

# CSV：一行一个簇
import csv
with io.open('chars/人物真值表.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['人物', '簇号', '头图数', '页数', '页码', '描述'])
    for p in PEOPLE:
        for cid in names_k.get(p, {}).get('clusters', []):
            ci = cinfo.get(cid)
            if ci:
                w.writerow([p, cid, ci['n'], len(ci['pages']),
                            ' '.join(str(x) for x in ci['pages']), ci['desc']])
    for cid in sorted(unassigned):
        ci = cinfo[cid]
        w.writerow(['未命名', cid, ci['n'], len(ci['pages']),
                    ' '.join(str(x) for x in ci['pages']), ci['desc']])

json.dump({'person': {p: {'clusters': names_k.get(p, {}).get('clusters', []),
                          'files': len(pf.get(p, [])),
                          'pages': sorted({page_of.get(f) for f in pf.get(p, [])
                                           if f in page_of})} for p in PEOPLE},
           'unassigned': {cid: {'n': cinfo[cid]['n'], 'pages': len(cinfo[cid]['pages'])}
                          for cid in sorted(unassigned)}},
          open('data/tmp/truth_table.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

print('生成 chars/人物真值表.md / .csv')
for p in PEOPLE:
    fs = pf.get(p, [])
    pg = sorted({page_of.get(f) for f in fs if f in page_of})
    print('  %-4s 簇%2d 张%4d 页%4d  p%d–p%d'
          % (p, len(names_k.get(p, {}).get('clusters', [])), len(fs), len(pg),
             pg[0], pg[-1]) if pg else '  %-4s 空' % p)
print('  未命名 簇%2d 张%4d 页%4d' % (len(unassigned), uf, upg))
print('  合计 簇%2d 张%4d' % (tot_c + len(unassigned), tot_f + uf))
