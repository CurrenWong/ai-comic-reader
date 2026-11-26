# -*- coding: utf-8 -*-
"""诊断：5 个试点页里，真值表标了几个已知角色的头？VLM 又叫出了哪些名字？"""
import io
import json
import os
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: p for p, v in T['person'].items() for e in v['entries']}
PAGES = [236, 48, 718, 875, 957]
V5 = json.load(io.open('data/tmp/pilot5/v5_items.json', encoding='utf-8'))

print('=== 5 页：真值表标注头数 vs 我检测到的头数 ===')
for pg in PAGES:
    tags = [e for e in ident.items()]
    lab = [(f, p) for f, p in ident.items()
           if '/' in f and f.split('/')[-1].split('_')[0].lstrip('0') == str(pg)]
    det = [x for x in V5 if x['page'] == pg]
    print('  p%04d：真值表标注 %d 张（%s）｜ 本次检测 %d 个框'
          % (pg, len(lab), dict(Counter(p for _, p in lab)) or '—', len(det)))

print('\n=== 全库：这 5 页在真值表里各角色出现的次数 ===')
for p, v in T['person'].items():
    pgs = Counter(x['page'] for x in v['entries'] if isinstance(x.get('page'), int))
    here = {pg: pgs.get(pg, 0) for pg in PAGES if pgs.get(pg)}
    print('  %-4s 全库 %d 张，其中这 5 页：%s' % (p, v['n'], here or '无'))

print('\n=== VLM 在这 5 页叫出的（非 unknown）名字 ===')
nm = defaultdict(Counter)
for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(line)
    f = r.get('file') or ''
    pg = None
    for part in f.split('/'):
        if part.startswith('p') and part[1:5].isdigit():
            pg = int(part[1:5])
    if pg not in PAGES:
        # 用 ocr 里的 page 号
        continue
    for pn in (r.get('vlm') or {}).get('panels') or []:
        for c in pn.get('chars') or []:
            n = c.get('name')
            if n and not str(n).startswith('unknown'):
                nm[pg][str(n)] += 1
for pg in PAGES:
    print('  p%04d：%s' % (pg, dict(nm.get(pg, {})) or '（无命名）'))

print('\n=== 结论参考 ===')
tot_lab = 0
for pg in PAGES:
    lab = [f for f in ident if f.split('/')[-1].split('_')[0].lstrip('0') == str(pg)]
    tot_lab += len(lab)
print('  5 页合计真值表标注 %d 张；本次检测 %d 个框' % (tot_lab, len([x for x in V5])))
print('  → 若标注远少于检测数，则"大多数头本来就不属于这五人"是正常结果，')
print('     不该指望已知角色占多数；这类页的目标是"给新角色命名"而非"找已知角色"。')
