# -*- coding: utf-8 -*-
"""按诚实标定的操作点（top3均值 τ=0.90）跑全库 3414 张，出「新认出」墙。
   标注 229 条用留一（排除自身）；未标注的用全锚点。簇只在已知侧不过关时兜底。
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/pilot5'
TAU = 0.90
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
CL = np.load(os.path.join(OUT, 'unk_clusters.npy'))
CHARS = sorted(set(ident.values()))
IDX = {c: np.array([hidx[f] for f in hf if ident.get(f) == c]) for c in CHARS}
OWN = {c: {int(i): k for k, i in enumerate(IDX[c])} for c in CHARS}
lab = np.array([hidx[f] for f in hf if f in ident])
labn = np.array([ident[f] for f in hf if f in ident])


def top3(i, c, self_ok):
    V = H[IDX[c]] @ H[i]
    if self_ok and int(i) in OWN[c]:
        V = np.delete(V, OWN[c][int(i)])
    return float(np.sort(V)[-3:].mean()) if len(V) else -1.0


stat = Counter()
new = defaultdict(list)
lab_map = {int(i): n for i, n in zip(lab, labn)}
for i in range(len(hf)):
    q = H[i]
    sc = {c: top3(i, c, int(i) in lab_map) for c in CHARS}
    b = max(sc, key=sc.get)
    if i in lab_map:
        stat['总'] += 1
        if sc[b] >= TAU:
            if b == lab_map[i]:
                stat['判对'] += 1
            else:
                stat['串角色'] += 1
                stat['错:' + lab_map[i] + '->' + b] += 1
        else:
            stat['判未知/簇'] += 1
    else:
        if sc[b] >= TAU:
            stat['新认出'] += 1
            new[b].append((round(sc[b], 3), hf[i]))
        else:
            stat['其余(归簇/未知)'] += 1

n = stat['总']
print('操作点：top3均值 τ=%.2f（无 σ 标准化）' % TAU)
print('① 标注 %d 条（留一）：判对 %d (%.1f%%)、串角色 %d (%.1f%%)、未过关 %d (%.1f%%)'
      % (n, stat['判对'], 100 * stat['判对'] / n, stat['串角色'], 100 * stat['串角色'] / n,
         stat['判未知/簇'], 100 * stat['判未知/簇'] / n))
print('   精度 %.1f%%' % (100 * stat['判对'] / max(1, stat['判对'] + stat['串角色'])))
for k in sorted(stat, key=lambda x: -stat[x]):
    if k.startswith('错:'):
        print('    %s %d' % (k, stat[k]))
print('② 未标注 %d 张：新认出 %d 张（%.1f%%）、其余 %d 归簇/未知'
      % (len(hf) - n, stat['新认出'], 100 * stat['新认出'] / (len(hf) - n), stat['其余(归簇/未知)']))
print('   分项：%s' % {c: len(new[c]) for c in CHARS})
for c in CHARS:
    if new[c]:
        pgs = Counter(int(os.path.basename(f)[:4]) for _, f in new[c])
        print('     %-4s %3d 张，涉及 %3d 页' % (c, len(new[c]), len(pgs)))
json.dump({'tau': TAU, 'labeled': {k: stat[k] for k in stat if not k.startswith('错')},
           'new': {c: len(new[c]) for c in CHARS}},
          io.open('data/tmp/op090_stats.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- 墙 ----------
def font(sz, bold=False):
    for p in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc']:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


TOPN, cols, cell, pad = 30, 10, 124, 6
rows_n = sum((min(TOPN, len(new[c])) + cols - 1) // cols for c in CHARS if new[c])
sheet = Image.new('RGB', (cols * (cell + pad) + 20, 92 + rows_n * (cell + pad + 30) + 40),
                  'white')
d = ImageDraw.Draw(sheet)
d.text((14, 10), '全库「新认出」（不在真值表内，top3均值 τ=0.90，按分数降序）—— 请确认/否掉',
       font=font(24, True), fill='black')
d.text((14, 44), '标注 229 条留一：判对 %d%%、串角色 %d%%、精度 %.1f%% ｜ 未标注 %d 张里新认出 %d 张'
       % (100 * stat['判对'] // n, 100 * stat['串角色'] // n,
          100 * stat['判对'] / max(1, stat['判对'] + stat['串角色']),
          len(hf) - n, stat['新认出']), font=font(14), fill=(110, 120, 132))
d.text((14, 68), '注：认不出的（含既有已知角色）会落到未知簇——这是召回问题，不是"被吸进簇"',
       font=font(14), fill=(190, 50, 40))
COL = {'清凝': (30, 100, 220), '老君': (200, 40, 40), '无限': (20, 150, 90),
       '玄离': (130, 60, 190), '明王': (200, 130, 0)}
y = 88
man = {}
for c in CHARS:
    if not new[c]:
        continue
    lst = sorted(new[c], reverse=True)[:TOPN]
    col = COL.get(c, (60, 60, 60))
    d.rectangle([14, y, 14 + 330, y + 24], fill=col)
    d.text((20, y + 2), '%s  新认出 %d 张（此处前 %d）' % (c, len(new[c]), len(lst)),
           font=font(17, True), fill=(255, 255, 255))
    y += 30
    man[c] = []
    for i2, (z, f) in enumerate(lst):
        r, cc = divmod(i2, cols)
        ox, oy = 16 + cc * (cell + pad), y + r * (cell + pad + 30)
        try:
            im = Image.open(f).convert('RGB')
            s = cell / max(im.size)
            sheet.paste(im.resize((max(1, int(im.size[0] * s)),
                                   max(1, int(im.size[1] * s)))), (ox, oy))
        except Exception:
            continue
        d.rectangle([ox - 1, oy - 1, ox + cell, oy + cell], outline=col, width=2)
        d.text((ox, oy + cell + 2), '%.2f %s' % (z, os.path.basename(f)[:-4]),
               font=font(13, True), fill=col)
        man[c].append({'file': f, 'z': z})
    y += ((len(lst) + cols - 1) // cols) * (cell + pad + 30)
wp = os.path.join(OUT, '全库新认出_τ090.jpg')
sheet.save(wp, quality=88)
print('\n墙 -> %s %s %dKB' % (wp, sheet.size, os.path.getsize(wp) // 1024))
json.dump(man, io.open(os.path.join(OUT, 'op090_new_manifest.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
