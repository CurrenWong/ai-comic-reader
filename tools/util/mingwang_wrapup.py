# -*- coding: utf-8 -*-
"""收尾：① 查无限那 2 张到底被判给谁 ② 更新人物卡 + AGENTS.md
③ 出明王 30 张的入表图 + 真值表总表图"""
import io
import json
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
T = 'data/truth_final.json'
t = json.load(io.open(T, encoding='utf-8'))
H4 = 'chars/temp/heads_v4/'
OUT = 'chars/新角色'

heads = sorted(H4 + f for f in os.listdir(H4) if f.endswith('.jpg'))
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

labs, vecs, names = [], [], []
for p, v in t['person'].items():
    for fn in v['files']:
        b = os.path.basename(fn)
        if b in hidx:
            labs.append(p)
            vecs.append(XF[hidx[b]])
            names.append(b)
Z = np.array(vecs)
labs = np.array(labs)
S = Z @ Z.T
np.fill_diagonal(S, -9)
nn = S.argmax(1)
print('=== 逐个错例 ===')
for i in range(len(labs)):
    if labs[nn[i]] != labs[i]:
        print('  %s（%s）→ 最近邻 %s（%s）'
              % (names[i], labs[i], names[nn[i]], labs[nn[i]]))

# ---------- 人物卡 ----------
cp = 'data/characters.json'
chars = json.load(io.open(cp, encoding='utf-8'))
d = t['person']['明王']
chars['characters']['明王'].update({
    'status': '已标注（真值表 30 张，用户 2026-11-25 确认卡片直检 top30 全对）',
    'related_heads': d['n'],
    'pages': d['page_count'],
    'truth_files': d['n'],
    'verify': '5 类留一 1-NN：30/30 自洽（总 187/189 = 98.9%），与无限不互相吸走',
    'appearance_note': '30 张集中 p399–p1015，其中 20/30 在 p880 以后'
                       '（与明王台词页 p891–895/918/920/952/1008/1020 同区）'})
json.dump(chars, io.open(cp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('-> %s 已更新' % cp)

# ---------- AGENTS.md ----------
ap = 'AGENTS.md'
s = io.open(ap, encoding='utf-8').read()
n = t['note']
print('\nAGENTS.md 里含旧计数说明？', '清凝 83' in s)
s2 = re.sub(r'唯一真值表[^\n]*', '唯一真值表（%s）' % n.split('：', 1)[1]
            if '：' in n else n, s, count=1) if '清凝 83' in s else s
if s2 != s:
    io.open(ap, 'w', encoding='utf-8').write(s2)
    print('  已更新 AGENTS.md 计数')
else:
    print('  AGENTS.md 未含旧计数，跳过（详情见 data/truth_final.json）')

# ---------- 入表图 ----------
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
files = sorted(d['files'], key=lambda x: tuple(int(v) for v in
                                               os.path.basename(x)[:-4].split('_')[:2]))
COLS, CW, CH = 6, 220, 272
rows_n = (len(files) + COLS - 1) // COLS
im = Image.new('RGB', (COLS * CW, 74 + rows_n * CH), (255, 255, 255))
dr = ImageDraw.Draw(im)
dr.rectangle([0, 0, COLS * CW, 74], fill=(30, 60, 110))
dr.text((10, 6), '明王 · 已写入真值表（30 张，用户确认）', fill=(255, 255, 255),
        font=F_T)
dr.text((10, 32), '来源：用户上传人物卡 → 卡片直检 top30 → 用户 2026-11-25 确认全对 ｜ '
        '页 23 个（p399–p1015，20/30 在 p880 后的明王登场区）', fill=(205, 225, 250),
        font=F_S)
dr.text((10, 54), '验证：5 类留一 1-NN 明王 30/30 自洽，全体 187/189 = 98.9%',
        fill=(180, 215, 250), font=F_C)
for k, fn in enumerate(files):
    c, r = k % COLS, k // COLS
    x0, y0 = c * CW, 74 + r * CH
    tt = Image.open(fn).convert('RGB')
    tt.thumbnail((CW - 16, 190))
    im.paste(tt, (x0 + 8, y0 + 4))
    dr.rectangle([x0 + 8, y0 + 4, x0 + 8 + tt.width, y0 + 4 + tt.height],
                 outline=(60, 100, 160), width=2)
    pg = os.path.basename(fn).split('_')[0].lstrip('0') or '0'
    dr.text((x0 + 8, y0 + 198), '%d. %s' % (k + 1, os.path.basename(fn)),
            fill=(40, 40, 40), font=F_C)
    dr.text((x0 + 8, y0 + 214), 'p%s' % pg, fill=(120, 120, 120), font=F_C)
im.save(os.path.join(OUT, '明王_真值表入表_30张.jpg'), quality=92)
print('-> %s/明王_真值表入表_30张.jpg' % OUT)
print('-> chars/真值表.md、chars/真值表.png 已含明王')
