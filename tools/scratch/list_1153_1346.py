# -*- coding: utf-8 -*-
"""列出簇 1153 / 1346 的成员，定位用户点名的排除项。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
unk = json.load(io.open('data/clusters/unknown_clusters.json', encoding='utf-8'))
for cid in (1153, 1346):
    c = next(x for x in unk if x['cluster'] == cid)
    fs = sorted(x.split('/')[-1] for x in c['files'])
    print('簇 %d：%d 张' % (cid, len(fs)))
    for i, f in enumerate(fs):
        print('   %2d %s' % (i + 1, f), end='')
        if (i + 1) % 4 == 0:
            print()
    print('\n')
print('用户排除项匹配：')
fs = sorted(x.split('/')[-1] for x in
            next(x for x in unk if x['cluster'] == 1153)['files'])
for pat in ['0711', '1011', '1012', '1013']:
    hit = [f for f in fs if f.startswith(pat)]
    print('  %s → %s' % (pat, hit or '（无）'))
