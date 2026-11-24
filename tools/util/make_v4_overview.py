# -*- coding: utf-8 -*-
"""v4 分族总览（判定结果表）→ md/png"""
import io
import json
import os
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')
PEOPLE = ['清凝', '老君', '无限', '玄离']
v4 = json.load(io.open('data/clusters/heads_v4_t016_groupsplit.json', encoding='utf-8'))
tv = json.load(io.open('data/truth_v4.json', encoding='utf-8'))
C = v4['clusters']

sizes = sorted((c['size'] for c in C.values()), reverse=True)
unk = [cid for cid, c in C.items() if not tv['clusters'][cid]['label']]
multi = [cid for cid, c in C.items() if c['n_groups'] > 1]
mixed_multi = [cid for cid in multi
               if sum(1 for v in C[cid]['groups'].values() if v >= 2) > 1]
conflicts = [cid for cid, c in tv['clusters'].items() if c['conflict']]
print('簇 %d / 未知 %d / 多判定簇 %d / 其中真有2种以上判定的 %d / 冲突 %d'
      % (len(C), len(unk), len(multi), len(mixed_multi), len(conflicts)))

L = []
A = L.append
A('# v4 分族总览（423 簇）\n')
A('> 编号空间与旧 1458 簇、v2(489)、v3(408) **都不兼容**；已确认的 159 条真值'
  '已迁移到 v4 簇号（`data/truth_v4.json`），冲突簇 **%d** 个。\n' % len(conflicts))
A('\n## 一、规模\n')
A('| 项 | 数量 |')
A('|---|---|')
A('| 簇总数 | %d |' % len(C))
A('| 未知簇（待你判断） | %d |' % len(unk))
A('| 其中含 ≥2 种判定的簇 | %d |' % len(multi))
A('| 其中真有 2 种以上判定的（每种 ≥2 张） | %d |' % len(mixed_multi))
A('| 只有 1 张的簇 | %d |' % sum(1 for s in sizes if s == 1))
A('| ≥6 张的簇 | %d |' % sum(1 for s in sizes if s >= 6))
A('| ≥11 张的簇 | %d |' % sum(1 for s in sizes if s >= 11))
A('| 冲突簇（含两个已确认的人） | %d |' % len(conflicts))
A('\n## 二、四人对应哪些 v4 簇\n')
A('| 人 | 簇数 | 已确认张数 | 簇号（按簇大小降序） |')
A('|---|---|---|---|')
for p in PEOPLE:
    lst = sorted(((int(cid), tv['clusters'][cid]['confirmed_n'], C[cid]['size'])
                  for cid in C if tv['clusters'][cid]['label'] == p),
                 key=lambda x: -x[2])
    A('| %s | %d | %d | %s |' % (p, len(lst), sum(x[1] for x in lst),
                                 ' '.join(str(x[0]) for x in lst)))
A('\n## 三、未知簇的判定预填（每组单独出图，你逐组回答）\n')
A('| 判定 | 未知簇中命中组数 | 涉及头图数 |')
A('|---|---|---|')
for p in PEOPLE:
    n_groups = n_imgs = 0
    for cid in unk:
        g = C[cid]['groups'].get(p, 0)
        if g >= 2:
            n_groups += 1
            n_imgs += g
    A('| %s | %d | %d |' % (p, n_groups, n_imgs))
A('\n## 四、含多种判定的簇（需要拆开回答）\n')
A('| 簇号 | 簇大小 | 各判定组（张数） |')
A('|---|---|---|')
for cid in sorted(multi, key=lambda x: -C[x]['size'])[:40]:
    g = ' / '.join('%s %d' % (k, v) for k, v in
                   sorted(C[cid]['groups'].items(), key=lambda kv: -kv[1]))
    A('| %s | %d | %s |' % (cid, C[cid]['size'], g))
A('\n## 五、最大的 25 个未知簇\n')
A('| 簇号 | 张数 | 判定分布 | 已确认 |')
A('|---|---|---|---|')
for cid in sorted(unk, key=lambda x: -C[x]['size'])[:25]:
    g = ' / '.join('%s %d' % (k, v) for k, v in
                   sorted(C[cid]['groups'].items(), key=lambda kv: -kv[1]))
    A('| %s | %d | %s | %s |' % (cid, C[cid]['size'], g,
                               tv['clusters'][cid]['label'] or '—'))
io.open('chars/头图聚类/v4分族总览.md', 'w', encoding='utf-8').write('\n'.join(L))
print('-> chars/头图聚类/v4分族总览.md')
