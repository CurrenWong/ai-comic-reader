# -*- coding: utf-8 -*-
"""红框（两法分歧）360 张：① 分歧时该信谁（用已确认样本标定）② 混淆对分布 ③ 对照卡"""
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

# ---------- 1. 分歧时该信谁（全 159 已确认样本） ----------
conf = [r for r in rows if r['confirmed']]
dis = [r for r in conf if r['clf'] != r['label']]
proto_right = sum(1 for r in dis if r['label'] == r['confirmed'])
clf_right = sum(1 for r in dis if r['clf'] == r['confirmed'])
print('=== 两法分歧时谁对（已确认 %d 张样本） ===' % len(conf))
print('  分歧 %d 张：原型对 %d，分类器对 %d，都不对 %d'
      % (len(dis), proto_right, clf_right, len(dis) - proto_right - clf_right))
if dis:
    print('  倾向：%s' % ('分类器更可靠' if clf_right > proto_right else
                          '原型更可靠' if proto_right > clf_right else '势均力敌'))

# ---------- 2. 红框的混淆对 ----------
direct = [r for r in rows if r['margin'] >= 0.04]
red = [r for r in direct if r['clf'] != r['label']]
pairs = Counter('%s → %s' % (r['label'], r['clf']) for r in red)
print('\n=== 红框 %d 张的混淆对 ===' % len(red))
for k, v in pairs.most_common():
    print('  %-12s %d 张' % (k, v))
hi = [r for r in red if r['clf_conf'] >= 0.8]
print('  其中分类器置信≥0.8：%d 张（最可能是原型错）' % len(hi))
print('  红框里已确认过的：%d 张（已知难例）'
      % sum(1 for r in red if r['confirmed']))

# ---------- 3. 对照卡：待判 | 原型判定代表照 | 分类器判定代表照 ----------
OUT = 'chars/红框复核'
os.makedirs(OUT, exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
CW, CH = 250, 236
COLS = 5
per_page = COLS * 5          # 25 张/页


def card(rs, path, title):
    ROWS_N = (len(rs) + COLS - 1) // COLS
    im = Image.new('RGB', (COLS * CW, ROWS_N * CH + 66), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 44], fill=(120, 20, 20))
    d.text((10, 6), title, fill=(255, 255, 255), font=F_T)
    d.text((10, 28), '每行：待判图 ｜ 原型判定代表照 ｜ 分类器判定代表照 ｜ '
           '（数字=与该角色原型集的相似度）', fill=(230, 230, 230), font=F_S)
    for k, r in enumerate(rs):
        x, y = (k % COLS) * CW, 66 + (k // COLS) * CH
        t = Image.open(H4 + r['file']).convert('RGB')
        t.thumbnail((108, 108))
        im.paste(t, (x + 8, y + 4))
        d.rectangle([x + 8, y + 4, x + 8 + t.width, y + 4 + t.height],
                    outline=COLOR[r['label']], width=2)
        d.text((x + 8, y + 116), r['file'][:14], fill=(60, 60, 60), font=F_C)
        d.text((x + 8, y + 132), '致信 %.2f' % r['clf_conf'], fill=(90, 90, 90), font=F_C)
        # 两边的代表照
        for j, (lab, sim) in enumerate([(r['label'], r['sim_p']), (r['clf'], r['sim_c'])]):
            gi = P[lab][0]
            tp = Image.open(H4 + os.path.basename(heads[gi])).convert('RGB')
            tp.thumbnail((98, 98))
            xx = x + 8 + j * 118
            im.paste(tp, (xx, y + 4))
            d.rectangle([xx, y + 4, xx + tp.width, y + 4 + tp.height],
                        outline=COLOR[lab], width=2)
            d.text((xx, y + 106), '原型 %s' % lab if j == 0 else '分类 %s' % lab,
                   fill=COLOR[lab], font=F_C)
            d.text((xx, y + 120), '%.2f' % sim, fill=COLOR[lab], font=F_C)
        d.text((x + 8, y + 150), 'margin %.3f' % r['margin'], fill=(120, 120, 120),
               font=F_C)
    im.save(path, quality=90)
    print('  -> %s（%d 张）' % (path, len(rs)))


hi_sorted = sorted(hi, key=lambda r: -r['clf_conf'])
card(hi_sorted[:25], os.path.join(OUT, '红框高置信_p1.jpg'),
     '红框复核（分类器置信≥0.8，共 %d 张）第 1/4 页' % len(hi))
card(hi_sorted[25:50], os.path.join(OUT, '红框高置信_p2.jpg'),
     '红框复核 第 2/4 页')
rest = [r for r in red if r not in hi]
card(sorted(rest, key=lambda r: -r['clf_conf'])[:25],
     os.path.join(OUT, '红框其余_p1.jpg'), '红框复核（其余，共 %d 张）第 1 页' % len(rest))
json.dump({'disagree_on_confirmed': len(dis), 'proto_right': proto_right,
           'clf_right': clf_right,
           'pairs': dict(pairs), 'red_n': len(red), 'hi_conf_n': len(hi),
           'hi_files': [r['file'] for r in hi]},
          io.open('data/tmp/red_review.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> chars/红框复核/（卡片已生成，共 %d 张红框）' % len(red))
