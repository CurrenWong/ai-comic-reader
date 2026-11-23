# -*- coding: utf-8 -*-
"""出「向量模型眼中的人物组合图」：每个模型 × 每个人，列出它认为最像该人的前 10 张图，
混入他派的用红框 + 真名标出——直接看模型把谁归到了一起。

输出：data/tmp/emb_groups.jpg、data/tmp/emb_mix.json
"""
import io
import json
import os
import sys
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

PEOPLE = ['老君', '无限', '玄离', '清凝']
MODELS = [('CLIP ViT-B/32', 'data/tmp/emb_clipvitbasepatch32'),
          ('DINOv2-small', 'data/tmp/emb_dinov2small'),
          ('SigLIP-B/16-224', 'data/tmp/emb_siglipbasepatch16224')]

pf = json.load(open('data/names_k_files.json', encoding='utf-8'))
page_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        page_of.setdefault(h['file'], int(r['page']))

owner = {}
for p, fs in pf.items():
    for f in fs:
        owner[f] = p

try:
    f_title = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
    f_head = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
    f_cap = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
except Exception:
    f_title = f_head = f_cap = ImageFont.load_default()

TOPK = 10
CW, CH = 96, 132          # 缩略图格
GAP = 8
ROW_H = CH + 34
W = 120 + (CW + GAP) * TOPK * len(MODELS)
H = 46 + ROW_H * len(PEOPLE)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)

mix = {}
for ci, (mname, base) in enumerate(MODELS):
    emb = np.load(base + '.npy')
    files = json.load(open(base + '.json', encoding='utf-8'))
    idx = {f: i for i, f in enumerate(files)}
    E = emb / np.linalg.norm(emb, axis=1, keepdims=True)

    for pi, p in enumerate(PEOPLE):
        fs = [f for f in pf.get(p, []) if f in idx]
        ids = [idx[f] for f in fs]
        c = E[ids].mean(axis=0)
        c /= np.linalg.norm(c)
        # 全部四人的图一起排，看模型认为谁最像他
        allf = [f for f in owner if f in idx]
        aidx = [idx[f] for f in allf]
        sims = E[aidx] @ c
        order = np.argsort(-sims)[:TOPK]
        picked = [(allf[k], float(sims[k])) for k in order]
        n_other = sum(1 for f, _ in picked if owner[f] != p)
        mix.setdefault(mname, {})[p] = {
            'top': [{'file': f, 'sim': round(s, 3), 'true': owner[f]} for f, s in picked],
            '混入他派': n_other,
        }

        x0 = 120 + ci * (CW + GAP) * TOPK
        y0 = 46 + pi * ROW_H
        d.text((8, y0 + 40), '%s' % p, fill=(20, 20, 20), font=f_head)
        d.text((8, y0 + 66), '%d 张' % len(fs), fill=(130, 130, 130), font=f_cap)
        for k, (f, s) in enumerate(picked):
            x = x0 + k * (CW + GAP)
            y = y0 + 8
            o = owner[f]
            if os.path.exists(f):
                im = Image.open(f).convert('RGB')
                im.thumbnail((CW - 6, CH - 26))
                sheet.paste(im, (x + 3, y + 3))
            if o != p:
                d.rectangle([x + 1, y + 1, x + CW - 3, y + CH - 27],
                            outline=(220, 30, 30), width=3)
            d.text((x + 3, y + CH - 22), 'p%d' % page_of.get(f, 0), fill=(140, 140, 140), font=f_cap)
            d.text((x + 3, y + CH - 8), ('%.2f' % s) if o == p else ('%s %.2f' % (o, s)),
                   fill=(200, 30, 30) if o != p else (110, 110, 110), font=f_cap)
    d.text((120 + ci * (CW + GAP) * TOPK, 12), mname, fill=(20, 20, 20), font=f_title)

d.line([(0, 44), (W, 44)], fill=(225, 225, 225))
for pi in range(len(PEOPLE) + 1):
    y = 46 + pi * ROW_H
    d.line([(0, y - 4), (W, y - 4)], fill=(238, 238, 238))

sheet.save('data/tmp/emb_groups.jpg', quality=92)
json.dump(mix, open('data/tmp/emb_mix.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

print('-> data/tmp/emb_groups.jpg（%d×%d）' % sheet.size)
for mname in mix:
    row = ' ｜ '.join('%s 混入%d/%d' % (p, mix[mname][p]['混入他派'], TOPK)
                      for p in PEOPLE)
    print('%-18s %s' % (mname, row))
