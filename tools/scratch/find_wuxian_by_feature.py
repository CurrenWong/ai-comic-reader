# -*- coding: utf-8 -*-
"""按用户提供的无限特征（白额带 + 绿/青瞳）检索头图，看归属情况。"""
import io
import json
import os
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')

desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

assign = json.load(open('data/truth_v2.json', encoding='utf-8'))['assign']
seeds = json.load(open('data/truth_seeds.json', encoding='utf-8'))
seed_of = {}
for p, its in seeds.items():
    for it in its:
        seed_of[it['file']] = p

GREEN = ['绿瞳', '青瞳', '蓝绿色', '青绿色', '碧绿', '翠绿', '绿色']
WHITE_BAND = ['白色额带', '白色发带', '白带', '白绑带', '白色布带', '白色头带', '白色额饰',
              '绷带', '布带']

rows = []
for f, d in desc_of.items():
    g = [k for k in GREEN if k in d]
    w = [k for k in WHITE_BAND if k in d]
    if g and w:
        a = assign.get(f)
        rows.append((f, page_of.get(f), d, (a[0] if a else None) or '未命名',
                     a[3] if a else '-', seed_of.get(f, '-'), g, w))

rows.sort(key=lambda r: (r[3], r[1]))
print('绿/青瞳 ＋ 白额带 共 %d 张，归属分布 %s'
      % (len(rows), dict(Counter(r[3] for r in rows))))
for f, pg, d, owner, bucket, seed, g, w in rows:
    print('  %-4s p%-5s %-6s %-4s %-30s %s'
          % (owner, pg, bucket, seed, d[:30], '、'.join(g + w)))

print('\n--- 只看「白带」但瞳色非绿 ---')
rows2 = []
for f, d in desc_of.items():
    w = [k for k in WHITE_BAND if k in d]
    g = [k for k in GREEN if k in d]
    if w and not g:
        a = assign.get(f)
        rows2.append((f, page_of.get(f), d, (a[0] if a else None) or '未命名',
                      a[3] if a else '-', seed_of.get(f, '-')))
rows2.sort(key=lambda r: (r[3], r[1]))
print('共 %d 张，归属 %s' % (len(rows2), dict(Counter(r[3] for r in rows2))))
for f, pg, d, owner, bucket, seed in rows2[:40]:
    print('  %-4s p%-5s %-4s %-4s %s' % (owner, pg, bucket, seed, d[:34]))
