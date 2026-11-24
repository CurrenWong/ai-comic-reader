# -*- coding: utf-8 -*-
"""列出 v4 里「真有 2 种以上判定（每种≥2张）」的簇，以及每个簇的分组图路径，供人眼复核。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
C = json.load(io.open('data/clusters/heads_v4_t016_groupsplit.json',
                      encoding='utf-8'))['clusters']
man = json.load(io.open('data/tmp/v4_sheets.json', encoding='utf-8'))
bypath = {m['path'].replace('/', os.sep): m for m in man}

REAL = []
for cid, c in C.items():
    strong = {k: v for k, v in c['groups'].items() if v >= 2}
    if len(strong) > 1:
        REAL.append((cid, c['size'], strong, c['groups']))
REAL.sort(key=lambda z: -z[1])
print('真有 2 种以上判定（每种≥2张）的簇：%d 个' % len(REAL))
print('\n簇号  簇大小  分组（张数）')
for cid, size, strong, groups in REAL:
    print('  %-4s %4d  %s' % (cid, size,
                              ' / '.join('%s %d' % (k, v)
                                         for k, v in sorted(groups.items(),
                                                            key=lambda kv: -kv[1]))))
print('\n需要我逐个看的「少数组」图：')
for cid, size, strong, groups in REAL:
    for k, v in sorted(groups.items(), key=lambda kv: kv[1]):
        if v < 2 or v == size:
            continue
        cand = [p for p in os.listdir('chars/头图聚类/v4')
                if p.startswith('簇%04d_%s_' % (int(cid), k))]
        for p in sorted(cand):
            print('   簇%-4s %s %2d 张  ->  chars/头图聚类/v4/%s' % (cid, k, v, p))
json.dump([{'cluster': c, 'size': s, 'strong': st, 'groups': g}
           for c, s, st, g in REAL],
          io.open('data/tmp/v4_real_mixed.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
