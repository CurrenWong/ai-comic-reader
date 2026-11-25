# -*- coding: utf-8 -*-
"""第二路检索（不依赖那张卡）：用「明王台词所在画格的头图」当原生参考，
再全库排序 → 与卡片检索对比。若两路结果重合，说明可信。

同时出：明王台词页那 69 张头图的挑选页（供你手选参考）。
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
NAME = '明王'
OUT = 'chars/新角色'
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)

heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
Xb = np.array([e[idx[h]] for h in heads])
Xe = np.load('data/tmp/emb_eva02_r224.npy')
ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
eidx = {k: i for i, k in enumerate(ef)}
Xe = np.array([Xe[eidx[h]] for h in heads])
norm = lambda A: A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
XF = np.hstack([norm(Xb), norm(Xe)])

loc = json.load(io.open('data/tmp/name_locations_ocr.json', encoding='utf-8'))
L = loc[NAME]
panels = [tuple(x) for x in L['panels']]
pages = set(L['pages'])
by_panel = defaultdict(list)
for h in os.listdir(H4):
    p, pa, k = h[:-4].split('_')[:3]
    by_panel[(int(p), pa)].append(h)

seed_files = []
for p, pid in panels:
    seed_files += by_panel.get((p, pid), [])
seed_files = list(dict.fromkeys(seed_files))
print('%s：台词命中画格 %d 个 → 原生参考头图 %d 张' % (NAME, len(panels), len(seed_files)))
page_files = [h for h in heads if int(os.path.basename(h).split('_')[0]) in pages]
print('台词页上头图 %d 张' % len(page_files))

if len(seed_files) >= 3:
    SI = [hidx[x] for x in seed_files]
    Z = XF[SI]
    cen = Z.mean(0)
    cen = cen / (np.linalg.norm(cen) + 1e-9)
    S = (XF @ cen) / 2.0
    order = np.argsort(-S)
    top_native = [os.path.basename(heads[i]) for i in order[:100]]
    print('\n原生参考top20：%s' % ', '.join(top_native[:20]))
    # 与卡片检索的重合度
    ref2 = json.load(io.open('data/char_ext/%s_ref2.json' % NAME, encoding='utf-8'))
    card_top = [x[0] for x in ref2['top200'][:30]]
    ov = len(set(card_top) & set(top_native[:30]))
    print('\n=== 两路检索对比 ===')
    print('  卡片检索 top30 与 原生参考 top30 重合 %d/30' % ov)
    print('  原生参考 top100 里落在明王台词页的 %d 张'
          % sum(1 for x in top_native if int(x.split('_')[0]) in pages))

    # 出对照图：原生参考top30 + 卡片top30
    COLS, CW, CH = 10, 150, 176
    rows = 1 + 3 + 3
    im = Image.new('RGB', (COLS * CW, 56 + rows * CH), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 56], fill=(30, 60, 110))
    d.text((10, 6), '明王：两路检索对照（卡片检索 vs 漫画原生检索）', fill=(255, 255, 255),
           font=F_T)
    d.text((10, 28), '上=台词所在画格的头图（原生参考种子）｜中=原生参考检索 top30｜'
           '下=卡片检索 top30 ｜ 重合 %d/30' % ov, fill=(205, 225, 250), font=F_S)
    y = 56
    d.rectangle([0, y, COLS * CW, y + 22], fill=(20, 110, 70))
    d.text((8, y + 2), '① 种子：明王台词所在画格里的 %d 张头图' % len(seed_files),
           fill=(255, 255, 255), font=F_S)
    for k, fn in enumerate(seed_files[:COLS]):
        t = Image.open(H4 + fn).convert('RGB')
        t.thumbnail((CW - 8, CH - 34))
        im.paste(t, (k * CW + 4, y + 26))
        d.rectangle([k * CW + 4, y + 26, k * CW + 4 + t.width, y + 26 + t.height],
                    outline=(20, 110, 70), width=2)
        d.text((k * CW + 4, y + 26 + t.height), fn[:9], fill=(20, 110, 70), font=F_C)
    y += CH
    d.rectangle([0, y, COLS * CW, y + 22], fill=(110, 40, 40))
    d.text((8, y + 2), '② 原生参考检索 top30', fill=(255, 255, 255), font=F_S)
    for k, fn in enumerate(top_native[:30]):
        c, r = k % COLS, k // COLS
        t = Image.open(H4 + fn).convert('RGB')
        t.thumbnail((CW - 8, CH - 34))
        im.paste(t, (c * CW + 4, y + 26 + r * CH))
        d.rectangle([c * CW + 4, y + 26 + r * CH, c * CW + 4 + t.width,
                     y + 26 + r * CH + t.height],
                    outline=(110, 40, 40) if fn not in set(card_top) else (200, 140, 20),
                    width=2)
        d.text((c * CW + 4, y + 26 + r * CH + t.height), fn[:9], fill=(60, 60, 60),
               font=F_C)
    y += 3 * CH
    d.rectangle([0, y, COLS * CW, y + 22], fill=(90, 90, 90))
    d.text((8, y + 2), '③ 卡片检索 top30（对比用）', fill=(255, 255, 255), font=F_S)
    for k, fn in enumerate(card_top[:30]):
        c, r = k % COLS, k // COLS
        t = Image.open(H4 + fn).convert('RGB')
        t.thumbnail((CW - 8, CH - 34))
        im.paste(t, (c * CW + 4, y + 26 + r * CH))
        d.rectangle([c * CW + 4, y + 26 + r * CH, c * CW + 4 + t.width,
                     y + 26 + r * CH + t.height], outline=(90, 90, 90), width=1)
        d.text((c * CW + 4, y + 26 + r * CH + t.height), fn[:9], fill=(120, 120, 120),
               font=F_C)
    im.save(os.path.join(OUT, '明王_两路检索对照.jpg'), quality=92)
    print('-> %s/明王_两路检索对照.jpg' % OUT)

# 台词页 69 张挑选页（供手选参考）
COLS, ROWS_N, CW, CH = 12, 6, 130, 152
PER = COLS * ROWS_N
for i in range(0, len(page_files), PER):
    chunk = page_files[i:i + PER]
    rows_n = (len(chunk) + COLS - 1) // COLS
    im = Image.new('RGB', (COLS * CW, rows_n * (CH + 18) + 58), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 44], fill=(20, 90, 60))
    d.text((8, 5), '明王台词页的全部头图 第 %d 页 ｜ 本页 %d 张（共 %d）'
           % (i // PER + 1, len(chunk), len(page_files)), fill=(255, 255, 255),
           font=F_T)
    d.text((8, 27), '绿框=台词所在画格内（最可能是他）；其余为同页其他角色 ｜ '
           '请从这里挑出真正的明王当参考', fill=(215, 245, 225), font=F_S)
    for j, h in enumerate(chunk):
        x, y = (j % COLS) * CW, 58 + (j // COLS) * (CH + 18)
        t = Image.open(H4 + h).convert('RGB')
        t.thumbnail((CW - 6, CH - 6))
        im.paste(t, (x + 3, y + 1))
        hit = h in set(seed_files)
        d.rectangle([x + 3, y + 1, x + 3 + t.width, y + 1 + t.height],
                    outline=(20, 140, 70) if hit else (190, 190, 190),
                    width=2 if hit else 1)
        d.text((x + 3, y + CH - 2), os.path.basename(h)[:11], fill=(60, 60, 60),
               font=F_C)
    im.save(os.path.join(OUT, '明王_台词页头图_第%d页.jpg' % (i // PER + 1)),
            quality=88)
print('-> %s/明王_台词页头图_第*.jpg' % OUT)
