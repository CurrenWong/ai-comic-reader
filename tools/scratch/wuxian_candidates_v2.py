# -*- coding: utf-8 -*-
"""无限候选检索 v2：锚点池补上 6 张用户确认的旧版无限图（chars/heads），A/B 两路合成一张接触印像。"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageOps, ImageDraw

os.chdir(r'D:\Project\AI_comic_reader')
PERSONS = ['清凝', '老君', '无限', '玄离', '明王']
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
print('dropped_no_v4 结构：', json.dumps(T.get('dropped_no_v4'), ensure_ascii=False)[:400])

hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy')
hidx = {f: i for i, f in enumerate(hf)}
xf = json.load(io.open('data/tmp/emb_extra_siglipbasepatch16224.json', encoding='utf-8'))
X = np.load('data/tmp/emb_extra_siglipbasepatch16224.npy')

# 无限锚点池：heads_v4 条目 + 用户上传 4 张参考图 + 旧版(用户确认、但不在 v4 里的 6 张)
wx_src, wx_vec = [], []
for e in T['person']['无限']['entries']:
    if e['file'] in hidx:
        wx_vec.append(H[hidx[e['file']]])
        wx_src.append(e['file'])
dropped = T.get('dropped_no_v4', {})
drop_names = set()
if isinstance(dropped, dict):
    for k, v in dropped.items():
        items = v if isinstance(v, list) else [v]
        for it in items:
            drop_names.add(os.path.basename(str(it)).replace('.jpg', '').replace('p', '', 1)
                           if str(it).startswith('chars/heads') else os.path.basename(str(it)))
for j, f in enumerate(xf):
    base = os.path.basename(f).replace('.jpg', '')
    if f.startswith('data/refs/wuxian'):
        wx_vec.append(X[j]); wx_src.append(f)
    elif 'chars/heads/' in f and (base in drop_names or base.lstrip('p') in
                                  {d.lstrip('p') for d in drop_names}):
        wx_vec.append(X[j]); wx_src.append(f)
WX = np.vstack(wx_vec)
print('\n无限锚点池 %d 个：' % len(wx_src))
for s in wx_src:
    print('   %s' % s)

# 其他四人的锚点池（同样补齐旧版，便于公平比较）
def pool_of(p):
    v = [H[hidx[e['file']]] for e in T['person'][p]['entries'] if e['file'] in hidx]
    for j, f in enumerate(xf):
        base = os.path.basename(f).replace('.jpg', '')
        if 'chars/heads/' in f and (base in drop_names or
                                   base.lstrip('p') in {d.lstrip('p') for d in drop_names}):
            v.append(X[j])
    return np.vstack(v)

sim_wx = (H @ WX.T)
maxs = sim_wx.max(axis=1)
votes = (sim_wx >= 0.90).sum(axis=1)
top5 = np.sort(sim_wx, axis=1)[:, -5:].mean(axis=1)
other = np.vstack([pool_of(p) for p in PERSONS if p != '无限'])
sim_other = (H @ other.T).max(axis=1)
anchor_mask = np.zeros(len(hf), bool)
for s in wx_src:
    if s in hidx:
        anchor_mask[hidx[s]] = True
cand = np.where(~anchor_mask)[0]
A = list(cand[np.argsort(-maxs[cand])][:30])
Aset = set(A)
B = sorted([i for i in cand if i not in Aset],
           key=lambda i: (-votes[i], -top5[i]))[:20]

def mk(i):
    return dict(i=int(i), max=float(maxs[i]), votes=int(votes[i]),
                page=hf[i].split('/')[-1].split('_')[0], top5=float(top5[i]),
                other=float(sim_other[i]), file=hf[i])
itemsA, itemsB = [mk(i) for i in A], [mk(i) for i in B]

cols, cell = 6, 150
rows = (len(itemsA) + len(itemsB) + cols - 1) // cols
im = Image.new('RGB', (cols * cell, rows * (cell + 22)), 'white')
dr = ImageDraw.Draw(im)
dr.text((6, 4), 'A1-A30 max-sim top30 / B1-B20 vote-count top20  (score votes page)', fill='black')
for k, it in enumerate(itemsA + itemsB):
    tag = ('A%d' % (k + 1)) if k < len(itemsA) else ('B%d' % (k - len(itemsA) + 1))
    r, c = divmod(k, cols)
    y = 20 + r * (cell + 22)
    try:
        p = Image.open(it['file']).convert('RGB')
        im.paste(ImageOps.fit(p, (cell - 6, cell - 6)), (c * cell + 3, y))
    except Exception:
        dr.text((c * cell + 8, y + 60), 'ERR', fill='red')
    dr.text((c * cell + 4, y + cell - 4),
            '%s %.3f v%d p%s' % (tag, it['max'], it['votes'], it['page']), fill='black')
im.save('data/tmp/wuxian_candidates.jpg', quality=90)
print('\n印像：data/tmp/wuxian_candidates.jpg')

md = ['# 无限候选头图（SigLIP 检索，2026-11-25）', '',
      '锚点池 **%d** 个：heads_v4 %d + 用户上传参考图 4 + 旧版已确认图 %d；库内头图 3414。'
      % (len(wx_src), sum(1 for s in wx_src if s in hidx),
         sum(1 for s in wx_src if 'chars/heads' in s)), '',
      '`max`=与锚点池最大余弦相似度；`votes`=相似度≥0.90 的锚点数；`五选一`=与无限比是否胜过其他四人；'
      '`页`=页码。**✗ 表示另一角色更像，多半是混进来的**。', '', '## A 路：max 相似度 top30', '',
      '| # | 文件 | 页 | max | votes | 五选一 |', '|---|---|---|---|---|---|']
for k, it in enumerate(itemsA, 1):
    md.append('| A%d | %s | %s | %.3f | %d | %s |'
              % (k, os.path.basename(it['file']), it['page'], it['max'], it['votes'],
                 '✓' if it['max'] >= it['other'] else '✗'))
md += ['', '## B 路：投票数 top20（找变体，已排除 A 路）', '',
       '| # | 文件 | 页 | max | votes | 均值top5 | 五选一 |', '|---|---|---|---|---|---|---|']
for k, it in enumerate(itemsB, 1):
    md.append('| B%d | %s | %s | %.3f | %d | %.3f | %s |'
              % (k, os.path.basename(it['file']), it['page'], it['max'], it['votes'],
                 it['top5'], '✓' if it['max'] >= it['other'] else '✗'))
io.open('docs/无限候选清单.md', 'w', encoding='utf-8').write('\n'.join(md))
json.dump({'anchors': wx_src, 'A': itemsA, 'B': itemsB},
          io.open('data/tmp/wuxian_candidates.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('清单：docs/无限候选清单.md')
print('\nA 路：')
for k, it in enumerate(itemsA, 1):
    print('  A%-2d %-16s p%-5s %.3f v%-2d %s' % (k, os.path.basename(it['file']), it['page'],
          it['max'], it['votes'], '✓' if it['max'] >= it['other'] else '✗'))
print('B 路：')
for k, it in enumerate(itemsB, 1):
    print('  B%-2d %-16s p%-5s %.3f v%-2d %s' % (k, os.path.basename(it['file']), it['page'],
          it['max'], it['votes'], '✓' if it['max'] >= it['other'] else '✗'))
