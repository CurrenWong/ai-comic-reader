# -*- coding: utf-8 -*-
"""全库 3414 张 heads_v4（原管线真头图）上跑 R2 规则的诚实统计：
   ① 标注的 229 条：留一后 判对/判进簇/判未知/判成别的
   ② 未标注的头里：被认成五人的有多少（=覆盖率扩张候选）、进簇多少、未知多少
   ③ 出「新认出已知角色」墙（不含真值表里的）供确认
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/pilot5'
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
CL = np.load(os.path.join(OUT, 'unk_clusters.npy'))
CHARS = sorted(set(ident.values()))
lab = np.array([hidx[f] for f in hf if f in ident])
labn = np.array([ident[f] for f in hf if f in ident])
CH = np.array(CHARS)
print('全库 %d 张，标注 %d 张（%s）' % (len(hf), len(lab), dict(Counter(labn))))

# 类内统计
mus, pool = {}, []
for c in CHARS:
    pos = np.where(labn == c)[0]
    vs = []
    for k in pos:
        o = lab[pos[pos != k]]
        if len(o) >= 3:
            vs.append(float(np.sort(H[lab[k]] @ H[o].T)[-3:].mean()))
    mus[c] = float(np.mean(vs))
    pool += vs
SIG = float(np.std(pool))
TAU = 0.30
print('类内 μ=%s σ=%.4f 门限 z≥%.2f' % ({c: round(mus[c], 3) for c in CHARS}, SIG, TAU))


def zscores(q, self_idx=None):
    """返回 {角色: z}；self_idx 给出时，该类若含该索引则从 top3 里剔除（留一）。"""
    out = {}
    for c in CHARS:
        s = H[lab[labn == c]] @ q
        if self_idx is not None:
            idx = np.where(lab == self_idx)[0]
            if len(idx):
                pos = np.where(labn == c)[0]
                k = int(np.where(pos == idx[0])[0][0]) if idx[0] in pos else -1
                if k >= 0:
                    s = np.delete(s, k)
        v = float(np.sort(s)[-3:].mean()) if len(s) else -1.0
        out[c] = (v - mus[c]) / SIG
    return out


stat = Counter()
new_hits = defaultdict(list)
for i, f in enumerate(hf):
    q = H[i]
    if f in ident:
        z = zscores(q, self_idx=i)
        b = max(z, key=z.get)
        stat['总'] += 1
        if z[b] >= TAU:
            if b == ident[f]:
                stat['判对'] += 1
            else:
                stat['判成别的已知'] += 1
                stat['错:' + ident[f] + '->' + b] += 1
        else:
            if int((CL @ q).argmax()) >= 0 and (CL @ q).max() > (H[lab] @ q).max() - 0.02:
                stat['判进簇'] += 1
            else:
                stat['判未知'] += 1
    else:
        z = zscores(q)
        b = max(z, key=z.get)
        if z[b] >= TAU:
            stat['未标注-认成五人'] += 1
            new_hits[b].append((float(z[b]), f))
        else:
            sc = CL @ q
            if sc.max() >= (H[lab] @ q).max():
                stat['未标注-进簇'] += 1
            else:
                stat['未标注-未知'] += 1

n = stat['总']
print('\n=== ① 标注的 %d 条（留一）===' % n)
for k in ['判对', '判成别的已知', '判进簇', '判未知']:
    print('  %-10s %3d (%.0f%%)' % (k, stat[k], 100 * stat[k] / n))
for k in sorted(stat, key=lambda x: -stat[x]):
    if k.startswith('错:'):
        print('    %s  %d' % (k, stat[k]))
print('\n=== ② 未标注的 %d 张 ===' % (len(hf) - n))
tot = len(hf) - n
for k in ['未标注-认成五人', '未标注-进簇', '未标注-未知']:
    print('  %-16s %4d (%.1f%%)' % (k, stat[k], 100 * stat[k] / tot))
print('  认成五人分项：%s' % {c: len(new_hits[c]) for c in CHARS})
for c in CHARS:
    lst = sorted(new_hits[c], reverse=True)
    if lst:
        pgs = Counter(int(os.path.basename(f)[:4]) for _, f in lst)
        print('    %-4s：%d 张，z %s~%s，涉及 %d 页（最多：%s）'
              % (c, len(lst), round(lst[-1][0], 2), round(lst[0][0], 2), len(pgs),
                 ' '.join('p%d×%d' % (p, k) for p, k in pgs.most_common(5))))
json.dump({'labeled': {k: stat[k] for k in ['判对', '判成别的已知', '判进簇', '判未知']},
           'unlabeled': {k: stat[k] for k in ['未标注-认成五人', '未标注-进簇', '未标注-未知']},
           'new_hits': {c: len(new_hits[c]) for c in CHARS}},
          io.open('data/tmp/full_lib_r2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------- ③ 新认出已知角色的墙 ----------
def font(sz, bold=False):
    for p in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc']:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


TOPN = 24
cols, cell, pad = 8, 132, 6
rows = sum(min(TOPN, len(new_hits[c])) > 0 for c in CHARS)
if rows:
    W = cols * (cell + pad) + 20
    Hh = 92 + sum(((min(TOPN, len(new_hits[c])) + cols - 1) // cols) * (cell + pad + 30) + 34
                  for c in CHARS)
    sheet = Image.new('RGB', (W, Hh), 'white')
    d = ImageDraw.Draw(sheet)
    d.text((14, 10), '全库新认出（不在真值表里，按 z 降序）—— 供你确认/否掉',
           font=font(24, True), fill='black')
    d.text((14, 44), '规则：类内 top3 均值 + 类内μ/共享σ（z≥0.30）；标注 229 条留一 判对 %d%%、进簇 %d%%'
           % (100 * stat['判对'] // n, 100 * stat['判进簇'] // n), font=font(14),
           fill=(110, 120, 132))
    d.text((14, 68), '未标注 %d 张里：认成五人 %d 张、进簇 %d、未知 %d'
           % (tot, stat['未标注-认成五人'], stat['未标注-进簇'], stat['未标注-未知']),
           font=font(14), fill=(190, 50, 40))
    COL = {'清凝': (30, 100, 220), '老君': (200, 40, 40), '无限': (20, 150, 90),
           '玄离': (130, 60, 190), '明王': (200, 130, 0)}
    y = 88
    for c in CHARS:
        if not new_hits[c]:
            continue
        lst = sorted(new_hits[c], reverse=True)[:TOPN]
        col = COL.get(c, (60, 60, 60))
        d.rectangle([14, y, 14 + 300, y + 24], fill=col)
        d.text((20, y + 2), '%s  新认出 %d 张（此处前 %d）' % (c, len(new_hits[c]), len(lst)),
               font=font(17, True), fill=(255, 255, 255))
        y += 30
        for i, (z, f) in enumerate(lst):
            r, cc = divmod(i, cols)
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
        y += ((len(lst) + cols - 1) // cols) * (cell + pad + 30)
    wp = os.path.join(OUT, '全库新认出_已知角色候选.jpg')
    sheet.save(wp, quality=88)
    print('\n墙 -> %s %s %dKB' % (wp, sheet.size, os.path.getsize(wp) // 1024))
