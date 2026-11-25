# -*- coding: utf-8 -*-
"""修路径 bug + 查清"原生种子"8 张到底是什么人（四分类 + 标签证据）。"""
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
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
tags = [r.split(',')[1] for r in io.open(
    r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3\selected_tags.csv',
    encoding='utf-8').read().splitlines()[1:]]
tidx = {t: i for i, t in enumerate(tags)}
pred4 = np.load('data/tmp/pred_fused.npy')
conf4 = np.load('data/tmp/pred_conf.npy')
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
loc = json.load(io.open('data/tmp/name_locations_ocr.json', encoding='utf-8'))
pages = set(loc[NAME]['pages'])
panels = [tuple(x) for x in loc[NAME]['panels']]
by_panel = defaultdict(list)
for h in os.listdir(H4):
    p, pa, k = h[:-4].split('_')[:3]
    by_panel[(int(p), pa)].append(h)
seed_files = list(dict.fromkeys([h for p, pid in panels for h in by_panel.get((p, pid), [])]))
print('原生种子 %d 张：四分类判定 %s'
      % (len(seed_files), dict(Counter(str(pred4[hidx[x]]) for x in seed_files))))
EV = ['headband', 'long_hair', 'short_hair', 'black_hair', 'brown_hair', 'red_hair',
      'purple_eyes', 'yellow_eyes', 'green_eyes', 'brown_eyes', 'blue_eyes',
      'mustache', 'beard', 'closed_eyes', 'hair_bun', 'ponytail', 'earring']
print('原生种子的标签均值（看长相线索）：')
tm = P[[hidx[x] for x in seed_files]].mean(axis=0)
print('  %s' % '、'.join('%s %.2f' % (t, float(tm[tidx[t]]))
                        for t in EV if t in tidx and float(tm[tidx[t]]) > 0.1))

# 重新出对照图（修好路径）
XF = None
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
SI = [hidx[x] for x in seed_files]
Z = XF[SI]
cen = Z.mean(0)
cen = cen / (np.linalg.norm(cen) + 1e-9)
S = (XF @ cen) / 2.0
order = np.argsort(-S)
top_native = [os.path.basename(heads[i]) for i in order[:100]]
ref2 = json.load(io.open('data/char_ext/%s_ref2.json' % NAME, encoding='utf-8'))
card_top = [x[0] for x in ref2['top200'][:30]]
ov = len(set(card_top) & set(top_native[:30]))
print('\n卡片 top30 ∪ 原生 top30 重合 %d/30' % ov)

COLS, CW, CH = 10, 150, 176
im = Image.new('RGB', (COLS * CW, 56 + 7 * CH), (255, 255, 255))
d = ImageDraw.Draw(im)
d.rectangle([0, 0, COLS * CW, 56], fill=(30, 60, 110))
d.text((10, 6), '明王：两路检索对照（卡片检索 vs 漫画原生检索）', fill=(255, 255, 255),
       font=F_T)
d.text((10, 28), '①种子=台词画格内头图 ｜ ②原生检索 top30 ｜ ③卡片检索 top30 ｜ '
       '两路重合 %d/30 ｜ 原生 top100 有 11 张落在明王台词页（随机期望 2）' % ov,
       fill=(205, 225, 250), font=F_S)
y = 56


def bar(text, color):
    global y
    d.rectangle([0, y, COLS * CW, y + 22], fill=color)
    d.text((8, y + 2), text, fill=(255, 255, 255), font=F_S)
    y += 26


def cells(files, color, mark=(), maxrow=1):
    global y
    for k, fn in enumerate(files):
        c, r = k % COLS, k // COLS
        t = Image.open(H4 + fn).convert('RGB')
        t.thumbnail((CW - 8, CH - 34))
        im.paste(t, (c * CW + 4, y + r * CH))
        col = (200, 140, 20) if fn in mark else color
        d.rectangle([c * CW + 4, y + r * CH, c * CW + 4 + t.width,
                     y + r * CH + t.height], outline=col, width=2)
        d.text((c * CW + 4, y + r * CH + t.height), fn[:9], fill=(60, 60, 60), font=F_C)
    y += maxrow * CH


bar('① 原生种子：明王台词所在画格内的 %d 张头图（四分类：%s）'
    % (len(seed_files), dict(Counter(str(pred4[hidx[x]]) for x in seed_files))),
    (20, 110, 70))
cells(seed_files[:10], (20, 110, 70))
bar('② 原生参考检索 top30（橙框=也在卡片检索 top30 里）', (110, 40, 40))
cells(top_native[:30], (110, 40, 40), mark=set(card_top), maxrow=3)
bar('③ 卡片检索 top30（四分类 27/30 判成无限）', (90, 90, 90))
cells(card_top[:30], (90, 90, 90), maxrow=3)
im = im.crop((0, 0, COLS * CW, min(im.height, y)))
im.save(os.path.join(OUT, '明王_两路检索对照.jpg'), quality=92)
print('-> %s/明王_两路检索对照.jpg' % OUT)

# 台词页挑选页（修好路径）
page_files = [os.path.basename(h) for h in heads
              if int(os.path.basename(h).split('_')[0]) in pages]
COLS, ROWS_N, CW, CH = 12, 6, 130, 152
PER = COLS * ROWS_N
sset = set(seed_files)
for i in range(0, len(page_files), PER):
    chunk = page_files[i:i + PER]
    rows_n = (len(chunk) + COLS - 1) // COLS
    im2 = Image.new('RGB', (COLS * CW, rows_n * (CH + 18) + 58), (255, 255, 255))
    d2 = ImageDraw.Draw(im2)
    d2.rectangle([0, 0, COLS * CW, 44], fill=(20, 90, 60))
    d2.text((8, 5), '明王台词页的全部头图 第 %d 页 ｜ 本页 %d 张（共 %d）'
            % (i // PER + 1, len(chunk), len(page_files)), fill=(255, 255, 255),
            font=F_T)
    d2.text((8, 27), '绿框=台词所在画格内（最可能是他）｜请从这里挑出真正的明王',
            fill=(215, 245, 225), font=F_S)
    for j, h in enumerate(chunk):
        x, y2 = (j % COLS) * CW, 58 + (j // COLS) * (CH + 18)
        t = Image.open(H4 + h).convert('RGB')
        t.thumbnail((CW - 6, CH - 6))
        im2.paste(t, (x + 3, y2 + 1))
        hit = h in sset
        d2.rectangle([x + 3, y2 + 1, x + 3 + t.width, y2 + 1 + t.height],
                     outline=(20, 140, 70) if hit else (190, 190, 190),
                     width=2 if hit else 1)
        d2.text((x + 3, y2 + CH - 2), h[:11], fill=(60, 60, 60), font=F_C)
    im2.save(os.path.join(OUT, '明王_台词页头图_第%d页.jpg' % (i // PER + 1)),
             quality=88)
print('-> %s/明王_台词页头图_第*.jpg（共 %d 张）' % (OUT, len(page_files)))
