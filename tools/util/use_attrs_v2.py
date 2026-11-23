# -*- coding: utf-8 -*-
"""把 v2 属性并入主属性表、CSV 与核对台。"""
import io
import json
import os

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

# 1) 合并验证用的属性（已命名的簇）进 v2 主表
v2p = 'data/tmp/cluster_attrs_v2.json'
v2 = json.load(open(v2p, encoding='utf-8'))
ver = json.load(open('data/tmp/attrs_verify.json', encoding='utf-8'))
n0 = len(v2)
for k, v in ver.items():
    v2.setdefault(k, v)
json.dump(v2, open(v2p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('v2 属性表：%d → %d 簇' % (n0, len(v2)))

# 2) CSV 改用 v2
P = 'tools/util/attrs_csv.py'
s = io.open(P, encoding='utf-8').read()
s = s.replace("attrs = json.load(open('data/tmp/cluster_attrs.json', encoding='utf-8'))",
              "attrs = json.load(open('data/tmp/cluster_attrs_v2.json', encoding='utf-8'))")
io.open(P, 'w', encoding='utf-8').write(s)

# 3) 核对台优先用 v2
Q = 'tools/util/build_review_html.py'
t = io.open(Q, encoding='utf-8').read()
t = t.replace("ATTRS = json.load(open('data/tmp/cluster_attrs.json', encoding='utf-8'))",
              "ATTRS = json.load(open('data/tmp/cluster_attrs_v2.json', encoding='utf-8'))")
io.open(Q, 'w', encoding='utf-8').write(t)
print('CSV 与核对台已切到 v2')
