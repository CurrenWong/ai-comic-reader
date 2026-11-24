# -*- coding: utf-8 -*-
"""依据「分歧时分类器 7/7 正确」重新定标：
- 判定改用分类器为主，原型 margin 只作弃权/排序信号
- 重算工作量分档
- 重出红框对照卡（标题写明建议按分类器）
"""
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
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
rows = json.load(io.open('data/tmp/labeled_with_evidence.json', encoding='utf-8'))
clf_pred = np.load('data/tmp/pred_fused.npy')
clf_conf = np.load('data/tmp/pred_conf.npy')
SIM = np.load('data/tmp/proto_sim.npy')
proto = json.load(io.open('data/tmp/prototypes.json', encoding='utf-8'))
P = {p: [hidx[f] for f in proto['prototypes'][p]] for p in PEOPLE}
for r in rows:
    gi = hidx[r['file']]
    r['clf'] = str(clf_pred[gi])
    r['clf_conf'] = float(clf_conf[gi])
    r['sim_p'] = float(SIM[gi, PEOPLE.index(r['label'])])
    r['sim_c'] = float(SIM[gi, PEOPLE.index(str(clf_pred[gi]))])

# ---------- 分类器为主的分档 ----------
print('=== 以分类器为主的新分档（全库 3414 张） ===')
b = {'≥0.95': [], '0.80–0.95': [], '0.60–0.80': [], '<0.60': []}
for r in rows:
    c = r['clf_conf']
    k = '≥0.95' if c >= 0.95 else '0.80–0.95' if c >= 0.8 else '0.60–0.80' if c >= 0.6 \
        else '<0.60'
    b[k].append(r)
for k in ['≥0.95', '0.80–0.95', '0.60–0.80', '<0.60']:
    print('  置信 %-9s %4d 张（%.0f%%）' % (k, len(b[k]), 100 * len(b[k]) / len(rows)))
conf_rows = [r for r in rows if r['confirmed']]
for k in ['≥0.95', '0.80–0.95', '0.60–0.80', '<0.60']:
    g = [r for r in conf_rows if r in b[k]]
    if g:
        acc = sum(1 for r in g if r['clf'] == r['confirmed']) / len(g)
        print('    已确认 %2d 张中分类器准确率 %.0f%%' % (len(g), acc * 100))
print('\n  分类器判定分布：%s' % dict(Counter(r['clf'] for r in rows)))
print('  原型判定分布：  %s' % dict(Counter(r['label'] for r in rows)))

# ---------- 重出红框卡 ----------
OUT = 'chars/红框复核'
os.makedirs(OUT, exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
CW, CH, COLS = 250, 250, 5
direct = [r for r in rows if r['margin'] >= 0.04]
red = [r for r in direct if r['clf'] != r['label']]
hi = sorted([r for r in red if r['clf_conf'] >= 0.8], key=lambda r: -r['clf_conf'])


def card(rs, path, title):
    ROWS_N = (len(rs) + COLS - 1) // COLS
    im = Image.new('RGB', (COLS * CW, ROWS_N * CH + 70), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 48], fill=(120, 20, 20))
    d.text((10, 6), title, fill=(255, 255, 255), font=F_T)
    d.text((10, 30), '分歧时分类器 7/7 正确 → **建议按分类器**（左=待判，中=分类器判定的代表照，'
           '右=原型判定的代表照）', fill=(255, 220, 220), font=F_S)
    for k, r in enumerate(rs):
        x, y = (k % COLS) * CW, 70 + (k // COLS) * CH
        t = Image.open(H4 + r['file']).convert('RGB')
        t.thumbnail((108, 108))
        im.paste(t, (x + 8, y + 4))
        d.rectangle([x + 8, y + 4, x + 8 + t.width, y + 4 + t.height],
                    outline=(120, 20, 20), width=2)
        d.text((x + 8, y + 116), r['file'][:14], fill=(60, 60, 60), font=F_C)
        d.text((x + 8, y + 132), '分类器致信 %.2f' % r['clf_conf'], fill=(90, 90, 90),
               font=F_C)
        for j, (lab, sim, tag) in enumerate([(r['clf'], r['sim_c'], '分类器'),
                                             (r['label'], r['sim_p'], '原型')]):
            gi = P[lab][0]
            tp = Image.open(H4 + os.path.basename(heads[gi])).convert('RGB')
            tp.thumbnail((98, 98))
            xx = x + 8 + j * 118
            im.paste(tp, (xx, y + 4))
            d.rectangle([xx, y + 4, xx + tp.width, y + 4 + tp.height],
                        outline=COLOR[lab], width=2)
            d.text((xx, y + 106), '%s %s' % (tag, lab), fill=COLOR[lab], font=F_C)
            d.text((xx, y + 120), '相似 %.2f%s' % (sim, ' ★' if j == 0 else ''),
                   fill=COLOR[lab], font=F_C)
        d.text((x + 8, y + 152), '原型 margin %.3f' % r['margin'],
               fill=(120, 120, 120), font=F_C)
    im.save(path, quality=90)
    print('  -> %s（%d 张）' % (path, len(rs)))


card(hi[:25], os.path.join(OUT, '红框复核_p1.jpg'),
     '红框复核 第 1/4 页 ｜分类器置信≥0.8 的 %d 张' % len(hi))
card(hi[25:50], os.path.join(OUT, '红框复核_p2.jpg'), '红框复核 第 2/4 页')
rest = sorted([r for r in red if r['clf_conf'] < 0.8], key=lambda r: -r['clf_conf'])
card(rest[:25], os.path.join(OUT, '红框复核_p3.jpg'),
     '红框复核 第 3 页 ｜其余 %d 张' % len(rest))
json.dump({k: len(v) for k, v in b.items()},
          io.open('data/tmp/workload_clf.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
