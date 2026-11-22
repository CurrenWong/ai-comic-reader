# -*- coding: utf-8 -*-
"""簇规模分布 + 与旧簇（146 个、84% 单成员）的对比。"""
import json
from collections import Counter

os = __import__('os')
os.chdir(r'D:\Project\AI_comic_reader')

cl = json.load(open('data/tmp/clusters_v4.json', encoding='utf-8'))
sizes = [c['n'] for c in cl]
print('新（20页/86头）：簇 %d 个，单成员 %d（%.0f%%），≥2 成员 %d'
      % (len(cl), sum(1 for s in sizes if s == 1),
         100.0 * sum(1 for s in sizes if s == 1) / len(cl),
         sum(1 for s in sizes if s >= 2)))
print('规模分布：', dict(sorted(Counter(sizes).items())))

old = json.load(open('data/person_graph3.json', encoding='utf-8'))['persons']
os_ = [len(p['members']) for p in old]
print('旧（全书 3808 头）：簇 %d 个，单成员 %d（%.0f%%）'
      % (len(old), sum(1 for s in os_ if s == 1),
         100.0 * sum(1 for s in os_ if s == 1) / len(old)))
