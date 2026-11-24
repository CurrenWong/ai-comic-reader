# -*- coding: utf-8 -*-
"""细看 WD 标签表：类别分布 + 角色标签长什么样。"""
import csv
import io
from collections import Counter

p = r'D:\Project\AI_comic_reader\data\tmp\selected_tags.csv'
rows = list(csv.reader(io.open(p, encoding='utf-8')))
body = rows[1:]
print('前 20 行:', body[:20])
print('\n类别分布:', Counter(r[2] for r in body).most_common())
chars = [r for r in body if r[2] == 'character']
print('\n角色类标签数:', len(chars))
for r in chars[:40]:
    print('   ', r[0], '|', r[1], '|', r[3][:40])
print('\n含 miku / tokyo / gundam 的:')
for r in body:
    if any(k in r[1].lower() for k in ['miku', 'gundam', 'titan', 'madoka']):
        print('   ', r[:4])
