# -*- coding: utf-8 -*-
"""查：玄离的 66 张命中图，分别落在哪些簇里？"""
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

g = json.load(open('data/person_graph3.json', encoding='utf-8'))['persons']
rule = json.load(open('data/rule_玄离.json', encoding='utf-8'))
hits = {h['file'] for h in rule['hits'] if h.get('file')}
pages = {h['page'] for h in rule['hits'] if h.get('page')}

print('规则命中 %d 张，覆盖 %d 页' % (len(hits), len(pages)))

rows = []
for p in g:
    inter = hits & set(p.get('members', []))
    if inter:
        rows.append((len(inter), p['id'], len(p.get('members', [])), len(p.get('pages', [])),
                     p.get('hair'), p.get('style'), str(p.get('rep_desc', ''))[:40]))
rows.sort(reverse=True)
print('\n重叠最多的簇：')
for r in rows[:10]:
    print('  命中 %2d 张  簇 %-5s 成员 %3d  页 %3d  发色 %-2s 发型 %-6s %s' % r)

# 覆盖情况：67/66 张里有多少能在任何簇找到
all_members = set()
for p in g:
    all_members |= set(p.get('members', []))
print('\n命中图里落在簇中的：%d/%d' % (len(hits & all_members), len(hits)))
