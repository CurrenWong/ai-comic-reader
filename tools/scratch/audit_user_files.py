# -*- coding: utf-8 -*-
"""核实：人工确认的具体条目在当前真值表里的下落。"""
import json
import os
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')

un = json.load(open('data/user_names.json', encoding='utf-8'))
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))
names_k = json.load(open('data/names_k.json', encoding='utf-8'))
clusters = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}

norm = lambda f: os.path.basename(f).lstrip('p')
f2k = {}
for cid, c in clusters.items():
    for f in c['files']:
        f2k.setdefault(norm(f), cid)
owner = {}
for p, v in names_k.items():
    for cid in v.get('clusters', []):
        owner.setdefault(cid, p)
where = {}
for p, fs in pf.items():
    for f in fs:
        where.setdefault(norm(f), p)

print('=== 人工补入成员（你点名/备注确认的）当前下落 ===')
for p, v in un.items():
    for f in v.get('extra_members') or []:
        b = norm(f)
        exists = os.path.exists(f) or os.path.exists(os.path.join('chars/temp/heads_v4', b + '.jpg'))
        k = f2k.get(b)
        print('  %-4s %-28s 磁盘存在=%-5s 落K簇=%-6s 该簇归属=%-4s 现人物名下=%s'
              % (p, os.path.basename(f), exists, k or '—',
                 owner.get(k, '未命名') if k else '—', where.get(b, '不在任何人物名下')))

print('\n=== 备注里的点名条目 ===')
checks = [('老君', 'p0066_?'), ('无限', 'p0103_?'), ('无限', 'p0223_?'),
          ('玄离', 'p0043_?'), ('郑先生', 'p0083_3_3.jpg'), ('清凝', 'p0235_?'),
          ('清凝', 'p0018_?'), ('清凝', 'p0067_?')]
for p, pat in checks:
    stem = pat.split('_')[0]
    hits = [f for f in where if f.startswith(stem + '_')]
    outs = [f for f in hits if where.get(f) != p]
    print('  %-4s %-14s 落簇表文件 %d 张，其中不在该人物名下 %d 张：%s'
          % (p, pat, len(hits), len(outs), ' '.join(
              '%s→%s' % (f, where.get(f, '无')) for f in outs[:6])))
