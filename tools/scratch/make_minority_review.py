# -*- coding: utf-8 -*-
"""清 v4 目录残留 + 把 9 个真混人簇的少数派合成一张复核图。"""
import io
import json
import os
import shutil

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'chars/头图聚类/v4'
man = json.load(io.open('data/tmp/v4_sheets.json', encoding='utf-8'))
keep = {os.path.basename(m['path']) for m in man}
removed = 0
for p in os.listdir(OUT):
    if p not in keep:
        os.remove(os.path.join(OUT, p))
        removed += 1
print('清理残留 %d 个，现存 %d 张（清单 %d）' % (removed, len(os.listdir(OUT)), len(keep)))

C = json.load(io.open('data/clusters/heads_v4_t016_groupsplit.json',
                      encoding='utf-8'))['clusters']
H4 = 'chars/temp/heads_v4/'
COLOR = {'清凝': (30, 100, 220), '老君': (200, 40, 40),
         '无限': (20, 150, 90), '玄离': (130, 60, 190)}
pred = np.load('data/tmp/pred_fused.npy') if False else None
import numpy as np
pred = np.load('data/tmp/pred_fused.npy')
confa = np.load('data/tmp/pred_conf.npy')
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {k: i for i, k in enumerate(heads)}

F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
CELL = 160

rows = []
for cid, c in C.items():
    strong = {k: v for k, v in c['groups'].items() if v >= 2}
    if len(strong) <= 1:
        continue
    main = max(strong, key=lambda k: strong[k])
    for lbl, n in c['groups'].items():
        if lbl == main or n < 2:
            continue
        files = [f for f in c['files'] if pred[hidx[H4 + f]] == lbl]
        rows.append((cid, c['size'], main, lbl, files))

W = 12
im = Image.new('RGB', (W * CELL, len(rows) * (CELL + 26) + 40), (255, 255, 255))
d = ImageDraw.Draw(im)
d.text((6, 8), 'v4 真混人簇的「少数派」复核图 ｜ 每行 = 一个簇的一个少数判定组 '
         '（主判定见标题）', fill=(150, 0, 0), font=F_T)
for r, (cid, size, main, lbl, files) in enumerate(rows):
    y = 40 + r * (CELL + 26)
    d.rectangle([0, y, W * CELL, y + CELL + 24], fill=(250, 250, 250))
    d.text((4, y + 3), '簇%s（主：%s %d 张）' % (cid, main, c_size := size),
           fill=COLOR.get(main, (0, 0, 0)), font=F_T)
    d.text((4, y + 22), '少数组：%s %d 张 →' % (lbl, len(files)),
           fill=COLOR.get(lbl, (0, 0, 0)), font=F_C)
    for k, f in enumerate(files[:W]):
        t = Image.open(H4 + f).convert('RGB')
        t.thumbnail((CELL - 8, CELL - 8))
        x = 4 + k * CELL
        im.paste(t, (x, y + 40))
        d.text((x, y + 40 + t.height), os.path.basename(f)[:9], fill=(90, 90, 90),
               font=F_C)
        d.text((x + 70, y + 40 + t.height), '%.2f' % confa[hidx[H4 + f]],
               fill=COLOR.get(lbl, (0, 0, 0)), font=F_C)
im.save('chars/头图聚类/v4_少数派复核.jpg', quality=92)
print('-> chars/头图聚类/v4_少数派复核.jpg（%d 行）' % len(rows))
for r in rows:
    print('   簇%-4s 主%-3s  少数 %s %d 张' % (r[0], r[2], r[3], len(r[4])))
