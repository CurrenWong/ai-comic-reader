# -*- coding: utf-8 -*-
"""对比：聚类标签传播 vs 原型判定；并出「角色卡」与「四选一对照卡」。"""
import io
import json
import os
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
COLOR = {'清凝': (30, 100, 220), '老君': (200, 40, 40),
         '无限': (20, 150, 90), '玄离': (130, 60, 190)}
TRAIT = {'清凝': '黑发 + 绿色发带 + 圆脸大眼', '老君': '八字胡 + 额头红点 + 发髻',
         '无限': '深色短发 + 额带 + 琥珀眼', '玄离': '深蓝紫发 + 紫眼 + 尖耳'}
OUT = 'chars/角色卡'
os.makedirs(OUT, exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)

proto = json.load(io.open('data/tmp/prototypes.json', encoding='utf-8'))
SIM = np.load('data/tmp/proto_sim.npy')
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(k): i for i, k in enumerate(heads)}
P = {p: [hidx[f] for f in proto['prototypes'][p]] for p in PEOPLE}

# ---------- 对照实验：聚类标签传播 vs 原型判定 ----------
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[os.path.basename(en['file'].replace('\\', '/'))] = p
v4 = json.load(io.open('data/clusters/heads_v4_t016_groupsplit.json',
                       encoding='utf-8'))['clusters']
cl_of = {f: cid for cid, c in v4.items() for f in c['files']}
lab = [f for f in heads if os.path.basename(f) in who]
lab = [os.path.basename(f) for f in lab]
cl_pred = {f: v4[cl_of[f]]['auto_label'] for f in lab if f in cl_of}
acc_cl = float(np.mean([cl_pred.get(f) == who[f] for f in lab]))
order = np.argsort(-SIM, axis=1)
proto_pred = {os.path.basename(heads[i]): PEOPLE[order[i, 0]] for i in range(len(heads))}
acc_pa = float(np.mean([proto_pred[f] == who[f] for f in lab]))
marg = {os.path.basename(heads[i]): float(SIM[i].max() - SIM[i][
    [j for j in np.argsort(-SIM[i]) if j != order[i, 0]][0]]) for i in range(len(heads))}
ok4 = [f for f in lab if proto_pred[f] == who[f]]
print('=== 同一批 %d 张已确认样本上 ===' % len(lab))
print('  A 聚类标签传播（v4 簇的多数判定）：%.1f%%' % (acc_cl * 100))
print('  C 原型最近邻（每人 12 张代表照）：%.1f%%' % (acc_pa * 100))
for thr in (0.04, 0.08, 0.12):
    sel = [f for f in lab if marg[f] >= thr]
    if sel:
        print('  C 且 margin≥%.2f：覆盖 %d/%d（%.0f%%），准确 %.1f%%'
              % (thr, len(sel), len(lab), len(sel) / len(lab) * 100,
                 np.mean([proto_pred[f] == who[f] for f in sel]) * 100))

# ---------- 疑似新角色：maxsim 最低的一批 ----------
mx = SIM.max(axis=1)
print('\nmaxsim 分布：p5=%.3f p25=%.3f 中位=%.3f p95=%.3f'
      % tuple(np.percentile(mx, [5, 25, 50, 95])))
newcand = sorted(range(len(heads)), key=lambda i: mx[i])[:40]
print('最不像四人的 40 张：', ', '.join(os.path.basename(heads[i]) for i in newcand[:10]), '...')

# ---------- 角色卡 ----------
for p in PEOPLE:
    ids = P[p]
    CELL = 170
    COLS = 6
    rows = (len(ids) + COLS - 1) // COLS
    im = Image.new('RGB', (COLS * CELL, rows * (CELL + 34) + 96), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CELL, 44], fill=COLOR[p])
    d.text((10, 6), '「%s」代表照 ×%d' % (p, len(ids)), fill=(255, 255, 255), font=F_T)
    d.text((10, 26), '视觉特征：%s ｜ 用这一组去比对未标注的头图' % TRAIT[p],
           fill=(255, 255, 255), font=F_S)
    for k, gi in enumerate(ids):
        x, y = (k % COLS) * CELL, 50 + (k // COLS) * (CELL + 34)
        t = Image.open(H4 + os.path.basename(heads[gi])).convert('RGB')
        t.thumbnail((CELL - 10, CELL - 10))
        im.paste(t, (x + 5, y))
        d.rectangle([x + 5, y, x + 5 + t.width, y + t.height], outline=COLOR[p], width=2)
        d.text((x + 5, y + t.height + 3), os.path.basename(heads[gi])[:9],
               fill=(90, 90, 90), font=F_C)
    im.save(os.path.join(OUT, '角色卡_%s.jpg' % p), quality=92)
print('\n角色卡 4 张 ->', OUT)

# ---------- 四选一对照卡（给存疑的头图） ----------
amb = [i for i in range(len(heads)) if marg[os.path.basename(heads[i])] < 0.04]
amb.sort(key=lambda i: mx[i])
print('存疑（margin<0.04）%d 张，先出最不像四人的 24 张对照卡' % len(amb))
PAGE = 12
CW, CH = 190, 200
for page in range(0, min(24, len(amb)), PAGE):
    chunk = amb[page:page + PAGE]
    im = Image.new('RGB', (5 * CW, len(chunk) * CH + 40), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((8, 8), '待判头图 × 四个角色的代表照（第 %d 组）｜ 左边是待判，右边依次是清凝/老君/无限/玄离'
           % (page // PAGE + 1), fill=(150, 0, 0), font=F_T)
    for r, i in enumerate(chunk):
        y = 40 + r * CH
        t = Image.open(H4 + os.path.basename(heads[i])).convert('RGB')
        t.thumbnail((CH - 14, CH - 14))
        im.paste(t, (6, y + 4))
        d.rectangle([6, y + 4, 6 + t.width, y + 4 + t.height], outline=(120, 120, 120), width=2)
        d.text((6, y + CH - 26), os.path.basename(heads[i])[:9], fill=(60, 60, 60), font=F_C)
        d.text((6, y + CH - 12), 'max %.2f' % mx[i], fill=(60, 60, 60), font=F_C)
        for c, p in enumerate(PEOPLE):
            x = CW + c * CW
            tp = Image.open(H4 + os.path.basename(heads[P[p][0]])).convert('RGB')
            tp.thumbnail((CH - 14, CH - 14))
            im.paste(tp, (x + 6, y + 4))
            d.rectangle([x + 6, y + 4, x + 6 + tp.width, y + 4 + tp.height],
                        outline=COLOR[p], width=2)
            d.text((x + 6, y + CH - 26), '%s %.2f' % (p, SIM[i, c]),
                   fill=COLOR[p], font=F_C)
            d.text((x + 6, y + CH - 12), os.path.basename(heads[P[p][0]])[:9],
                   fill=(120, 120, 120), font=F_C)
    im.save(os.path.join(OUT, '四选一对照卡_%d.jpg' % (page // PAGE + 1)), quality=90)
print('对照卡 ->', OUT)
