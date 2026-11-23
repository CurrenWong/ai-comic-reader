# -*- coding: utf-8 -*-
"""修正干净集来源：清凝/玄离用旧编号文件（旧 clusters_full.json），无限按文件名取。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\eval_clean.py'
s = io.open(P, encoding='utf-8').read()

old_block = """CLEAN = {}
# 玄离：最初人工确认的 K06（剔除 2 张）
k06 = clusters.get('K06')
if k06:
    exc = set(names.get('玄离', {}).get('exclude', []))
    CLEAN['玄离'] = [f for f in k06['files'] if f not in exc][:40]
# 清凝：K02 + K07
CLEAN['清凝'] = (clusters.get('K02', {}).get('files', []) +
                 clusters.get('K07', {}).get('files', []))[:60]
# 老君：绑带率高的簇
LJ = ['K019', 'K035', 'K047', 'K051', 'K052']
CLEAN['老君'] = [f for cid in LJ for f in clusters.get(cid, {}).get('files', [])][:60]
# 无限：人工逐张点认的
CLEAN['无限'] = [f for f in names.get('无限', {}).get('files', [])
                 if f.startswith(('0227', '0228', '0230', '0523', '0541', '0542', '0705', '0809'))]"""

new_block = """old = {c['id']: c for c in json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))}
CLEAN = {}
# 玄离：最初人工确认的 K06（剔除 2 张）
k06 = old.get('K06')
if k06:
    exc = set(names.get('玄离', {}).get('exclude', []))
    CLEAN['玄离'] = [f for f in k06['files'] if f not in exc][:40]
# 清凝：旧编号 K02 + K07（用户人工确认）
CLEAN['清凝'] = (old.get('K02', {}).get('files', []) +
                 old.get('K07', {}).get('files', []))[:60]
# 老君：绑带率高的簇（自动判定里最可靠的一批）
LJ = ['K019', 'K035', 'K047', 'K051', 'K052']
CLEAN['老君'] = [f for cid in LJ for f in clusters.get(cid, {}).get('files', [])][:60]
# 无限：人工逐张点认的 8 张
MANUAL = ('0227_4_1', '0228_1_1', '0230_4_1', '0523_2_1', '0541_5_2',
          '0542_2_1', '0705_4_1', '0809_5_1')
allfiles = set(pf.get('无限', []))
CLEAN['无限'] = [f for f in allfiles if os.path.basename(f) in MANUAL]"""

if old_block in s:
    s = s.replace(old_block, new_block)
    io.open(P, 'w', encoding='utf-8').write(s)
    print('已修正干净集来源')
else:
    print('锚点未找到')

import ast
ast.parse(io.open(P, encoding='utf-8').read())
print('ok')
