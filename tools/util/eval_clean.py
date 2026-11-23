# -*- coding: utf-8 -*-
"""用「人工确认」的干净子集评测三个嵌入模型。

干净集定义：
  玄离 = 最初人工圈定的 24 张（K06 剔除 2 张后）
  清凝 = 用户人工确认的 K02+K07 及并入的 2 张
  老君 = 规则判定里绑带率 ≥40% 的簇（最可靠的自动结果）
  无限 = 用户逐张点认的 8 张
"""
import io
import json
import os

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')

MODELS = {
    'CLIP ViT-B/32': 'data/tmp/emb_clipvitbasepatch32.npy',
    'DINOv2-small': 'data/tmp/emb_dinov2small.npy',
    'SigLIP-base': 'data/tmp/emb_siglipbasepatch16224.npy',
}

# 干净集
clusters = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}
names = json.load(open('data/names_k.json', encoding='utf-8'))
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))

old = {c['id']: c for c in json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))}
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
CLEAN['无限'] = [f for f in allfiles if os.path.basename(f) in MANUAL]

for k, v in CLEAN.items():
    print('干净集 %-4s %3d 张' % (k, len(v)))

page_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        page_of.setdefault(h['file'], int(r['page']))

print('\n%-16s %s' % ('模型', '  '.join('%-6s' % k for k in CLEAN)))
for name, path in MODELS.items():
    if not os.path.exists(path):
        continue
    emb = np.load(path)
    meta = path.replace('.npy', '.json')
    files = json.load(open(meta, encoding='utf-8'))
    idx = {f: i for i, f in enumerate(files)}
    S = emb @ emb.T
    np.fill_diagonal(S, -2.0)
    nn = S.argmax(axis=1)
    out = []
    for person, fs in CLEAN.items():
        ids = [idx[f] for f in fs if f in idx]
        if not ids:
            out.append('  --  ')
            continue
        hit = sum(1 for i in ids if files[nn[i]] in set(fs))
        out.append('%-6s' % ('%.0f%%' % (100.0 * hit / len(ids))))
    print('%-16s %s' % (name, '  '.join(out)))
