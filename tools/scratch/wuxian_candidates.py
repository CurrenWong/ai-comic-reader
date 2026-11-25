# -*- coding: utf-8 -*-
"""检索「无限」的候选头图：两路召回 + 接触印像 + 清单。

A 路：max 相似度（找同一造型的近邻）
B 路：锚点投票数（≥0.90 的锚点有几个）+ 均值（找造型变体，如换发色的少年形态）
锚点池 = truth_final 的无限条目(heads_v4 部分) + 旧版 chars/heads 的无限图 + 用户上传的 4 张 wuxian 参考图
"""
import io
import json
import os
from collections import defaultdict

import numpy as np
from PIL import Image, ImageOps, ImageDraw

os.chdir(r'D:\Project\AI_comic_reader')
PERSONS = ['清凝', '老君', '无限', '玄离', '明王']
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))

# ---------- 载入嵌入 ----------
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))  # 3414 heads
H = np.load('data/tmp/emb_siglipbasepatch16224.npy')
hidx = {f: i for i, f in enumerate(hf)}
xf = json.load(io.open('data/tmp/emb_extra_siglipbasepatch16224.json', encoding='utf-8'))  # 10 extra
X = np.load('data/tmp/emb_extra_siglipbasepatch16224.npy')

# ---------- 每角色锚点池 ----------
pool = {}
for p in PERSONS:
    v, src = [], []
    for e in T['person'][p]['entries']:
        if e['file'] in hidx:
            v.append(H[hidx[e['file']]])
            src.append(e['file'])
    for j, f in enumerate(xf):
        base = os.path.basename(f).replace('.jpg', '')
        is_wx = f.startswith('data/refs/wuxian') or \
            ('chars/heads/' in f and base in
             [os.path.basename(x).replace('.jpg', '') for x in T['person']['无限']['files']])
        if p == '无限' and is_wx:
            v.append(X[j])
            src.append(f)
    pool[p] = (np.vstack(v), src)
    print('%-4s 锚点池 %d 个（heads_v4 %d + 额外 %d）'
          % (p, len(src), sum(1 for s in src if s in hidx), sum(1 for s in src if s not in hidx)))

WX, wx_src = pool['无限']
wx_set = set(wx_src)
print('\n无限的锚点来源明细：')
for s in wx_src:
    print('   %s' % s)

# ---------- 检索 ----------
sim_wx = (H @ WX.T)                      # 3414 × n_anchor
maxs = sim_wx.max(axis=1)
votes = (sim_wx >= 0.90).sum(axis=1)
top5 = np.sort(sim_wx, axis=1)[:, -5:].mean(axis=1)
cent = (H @ WX.mean(axis=0)[None, :].T)[:, 0]

# 五选一：与无限比 vs 与其余四人比
other = np.vstack([pool[p][0] for p in PERSONS if p != '无限'])
sim_other = (H @ other.T).max(axis=1)
is_top = maxs >= sim_other

anchor_mask = np.zeros(len(hf), bool)
for s in wx_src:
    if s in hidx:
        anchor_mask[hidx[s]] = True

cand = np.where(~anchor_mask)[0]
order_max = cand[np.argsort(-maxs[cand])]
# B 路：投票数优先，再看均值；排除 A 路已选
A = list(order_max[:30])
Aset = set(A)
B_pool = [i for i in cand if i not in Aset]
B = sorted(B_pool, key=lambda i: (-votes[i], -top5[i]))[:20]

# ---------- 接触印像 ----------
def sheet(items, path, title):
    cols, cell = 6, 150
    rows = (len(items) + cols - 1) // cols
    im = Image.new('RGB', (cols * cell, rows * (cell + 22)), 'white')
    dr = ImageDraw.Draw(im)
    dr.text((6, 4), title, fill='black')
    for k, it in enumerate(items):
        r, c = divmod(k, cols)
        y = 20 + r * (cell + 22)
        f = hf[it['i']]
        try:
            p = Image.open(f).convert('RGB')
            p = ImageOps.fit(p, (cell - 6, cell - 6))
            im.paste(p, (c * cell + 3, y))
        except Exception:
            dr.text((c * cell + 8, y + 60), 'ERR', fill='red')
        dr.text((c * cell + 4, y + cell - 2),
                '%.3f v%d p%s' % (it['max'], it['votes'], it['page']), fill='black')
    im.save(path, quality=90)
    return path

itemsA = [dict(i=int(i), max=float(maxs[i]), votes=int(votes[i]), page=hf[i].split('/')[-1].split('_')[0],
               top5=float(top5[i]), other=float(sim_other[i])) for i in A]
itemsB = [dict(i=int(i), max=float(maxs[i]), votes=int(votes[i]), page=hf[i].split('/')[-1].split('_')[0],
               top5=float(top5[i]), other=float(sim_other[i])) for i in B]
sheet(itemsA, 'data/tmp/wuxian_A.jpg', 'A: max-sim top30')
sheet(itemsB, 'data/tmp/wuxian_B.jpg', 'B: vote-count top20 (excl. A)')
print('\nA 路：data/tmp/wuxian_A.jpg   B 路：data/tmp/wuxian_B.jpg')

# ---------- 清单 ----------
md = ['# 无限候选头图（SigLIP 检索，2026-11-25）', '',
      '锚点池 %d 个（heads_v4 %d + 旧版/上传参考 %d）；库内头图 3414 张。' % (
          len(wx_src), sum(1 for s in wx_src if s in hidx),
          sum(1 for s in wx_src if s not in hidx)), '',
      '`max`=与锚点池的最大余弦相似度；`votes`=相似度≥0.90 的锚点数；'
      '`五选一`=与无限比是否胜过其他四人；`页`=页码。', '', '## A 路：max 相似度 top30', '',
      '| # | 文件 | 页 | max | votes | 五选一 |', '|---|---|---|---|---|---|']
for k, it in enumerate(itemsA, 1):
    md.append('| %d | %s | %s | %.3f | %d | %s |'
              % (k, os.path.basename(hf[it['i']]), it['page'], it['max'], it['votes'],
                 '✓' if it['max'] >= it['other'] else '✗(其他更高)'))
md += ['', '## B 路：投票数 top20（变体 hunting，已排除 A 路）', '',
       '| # | 文件 | 页 | max | votes | 均值top5 | 五选一 |', '|---|---|---|---|---|---|---|']
for k, it in enumerate(itemsB, 1):
    md.append('| %d | %s | %s | %.3f | %d | %.3f | %s |'
              % (k, os.path.basename(hf[it['i']]), it['page'], it['max'], it['votes'],
                 it['top5'], '✓' if it['max'] >= it['other'] else '✗(其他更高)'))
io.open('docs/无限候选清单.md', 'w', encoding='utf-8').write('\n'.join(md))
json.dump({'A': itemsA, 'B': itemsB}, io.open('data/tmp/wuxian_candidates.json', 'w',
          encoding='utf-8'), ensure_ascii=False, indent=1)
print('清单：docs/无限候选清单.md')

# 打印 A 路前 30 简表
print('\nA 路 top30（文件 / 页 / max / votes / 五选一）：')
for k, it in enumerate(itemsA, 1):
    print('  %2d %-18s p%-5s %.3f v%-3d %s'
          % (k, os.path.basename(hf[it['i']]), it['page'], it['max'], it['votes'],
             '✓' if it['max'] >= it['other'] else '✗'))
print('\nB 路 top20：')
for k, it in enumerate(itemsB, 1):
    print('  %2d %-18s p%-5s %.3f v%-3d 均值%.3f %s'
          % (k, os.path.basename(hf[it['i']]), it['page'], it['max'], it['votes'],
             it['top5'], '✓' if it['max'] >= it['other'] else '✗'))
