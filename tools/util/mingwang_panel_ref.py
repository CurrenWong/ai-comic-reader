# -*- coding: utf-8 -*-
"""用"原图匹配命中的画格"反推明王头图 → 重新检索 top30。
① 卡（头部裁剪）与全部 4274 画格匹配 → top 命中画格（多数落在明王台词页）
② 命中画格内的头图 → 其中与卡最像的作为"画格确认"的明王样本
③ 用这些样本做原型，全库排序 → 新 top30（与卡片直检对比）
"""
import io
import json
import os
import sys
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
sys.path.insert(0, 'tools/pipeline')
try:
    import stub_torchaudio  # noqa
except Exception:
    pass
H4 = 'chars/temp/heads_v4/'
NAME = '明王'
OUT = 'chars/新角色'

# --- 载入头图嵌入（融合） ---
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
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
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}

# --- 画格匹配结果（SigLIP 单塔，够用于定位） ---
E = np.load('data/tmp/panel_emb_siglip.npy')
pf = json.load(io.open('data/tmp/panel_emb_siglip.json', encoding='utf-8'))
from transformers import AutoProcessor, SiglipModel
import torch
proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
model = SiglipModel.from_pretrained('google/siglip-base-patch16-224').eval()
crop = Image.open('data/tmp/ref_crops/best_head.jpg').convert('RGB')
with torch.no_grad():
    inp = proc(images=[crop], return_tensors='pt')
    v = model.get_image_features(**inp)
    if not torch.is_tensor(v):
        v = v.pooler_output
    v = (v / v.norm(dim=-1, keepdim=True)).numpy()[0]
S = E @ v
o = np.argsort(-S)

loc = json.load(io.open('data/tmp/name_locations_ocr.json', encoding='utf-8'))
pages = set(loc[NAME]['pages'])
print('%s 台词页 %d 个：%s' % (NAME, len(pages), sorted(pages)))
hit = [int(pf[i].split('|p')[1].split('#')[0]) for i in o[:40]]
onp = sum(1 for p in hit if p in pages)
print('画格匹配 top40 落在明王台词页的 %d/40（随机期望 %.1f ← %.0f 倍富集）'
      % (onp, 40 * len(pages) / 1028, onp / max(1e-9, 40 * len(pages) / 1028)))

# --- 命中画格内的头图 ---
hrows = {}
for l in io.open('data/heads.jsonl', encoding='utf-8'):
    r = json.loads(l)
    hrows[r['key']] = [os.path.basename(h['file']) for h in r['heads']]
cand = []
for i in o[:60]:
    key = pf[i].split('|p')[1]
    pg, pid = key.split('#')
    files = hrows.get('%s_%s' % (pg, pid), [])
    if not files:
        continue
    sc = max(XF[hidx[x]] @ np.hstack([v, v]) / 2.0 for x in files if x in hidx)
    best = max((x for x in files if x in hidx),
               key=lambda x: XF[hidx[x]] @ np.hstack([v, v]))
    cand.append((best, float(S[i]), float(sc), int(pg), pid,
                 pg in {str(x) for x in pages}))
seen, cands = set(), []
for c in cand:
    if c[0] not in seen:
        seen.add(c[0])
        cands.append(c)
print('\n画格确认的候选头图 %d 张（画格分/头图分/页）：' % len(cands))
for c in cands[:20]:
    print('  %-14s 画格%.3f 头图%.3f p%-5s panel%-3s %s'
          % (c[0], c[1], c[2], c[3], c[4], '★台词页' if c[5] else ''))

seed = [c[0] for c in cands if c[1] >= 0.855]
print('\n采用画格分≥0.855 的 %d 张作为原型' % len(seed))
SI = [hidx[x] for x in seed]
Z = XF[SI]
cen = Z.mean(0)
cen /= (np.linalg.norm(cen) + 1e-9)
S2 = (XF @ cen) / 2.0
o2 = np.argsort(-S2)
top2 = [(os.path.basename(heads[i]), float(S2[i])) for i in o2[:30]]
print('\n=== 画格反推检索 top30 ===')
for k, (fn, s) in enumerate(top2, 1):
    print('  %2d. %-14s %.3f' % (k, fn, s))

ref2 = json.load(io.open('data/char_ext/%s_ref2.json' % NAME, encoding='utf-8'))
card_top = [x[0] for x in ref2['top200'][:30]]
ov = len(set(card_top) & {x[0] for x in top2})
print('\n与卡片直检 top30 重合 %d/30' % ov)
Z2 = XF[[hidx[x[0]] for x in top2]]
i2 = np.triu_indices(30, 1)
print('画格反推 top30 内部相似度 %.3f（四人同人参考 0.715）'
      % float((Z2 @ Z2.T)[i2].mean() / 2))

# --- 出图 ---
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
COLS, CW, CH = 10, 150, 176
im = Image.new('RGB', (COLS * CW, 56 + 1 * CH + 30 + 3 * CH), (255, 255, 255))
d = ImageDraw.Draw(im)
d.rectangle([0, 0, COLS * CW, 56], fill=(30, 60, 110))
d.text((10, 6), '明王：由「原图匹配命中的画格」反推的 top30', fill=(255, 255, 255),
       font=F_T)
d.text((10, 28), '画格匹配 top40 有 %d/40 落在明王台词页（随机期望 %.1f）→ 卡=明王；'
       '本组内部相似度 %.2f' % (onp, 40 * len(pages) / 1028,
                              float((Z2 @ Z2.T)[i2].mean() / 2)),
       fill=(205, 225, 250), font=F_S)
y = 56
d.rectangle([0, y, COLS * CW, y + 22], fill=(20, 110, 70))
d.text((8, y + 2), '① 画格确认的原型 %d 张（命中画格内与卡最像的头图）' % len(seed),
       fill=(255, 255, 255), font=F_S)
for k, fn in enumerate(seed[:COLS]):
    t = Image.open(H4 + fn).convert('RGB')
    t.thumbnail((CW - 8, CH - 34))
    im.paste(t, (k * CW + 4, y + 26))
    d.rectangle([k * CW + 4, y + 26, k * CW + 4 + t.width, y + 26 + t.height],
                outline=(20, 110, 70), width=2)
    d.text((k * CW + 4, y + 26 + t.height), fn[:9], fill=(20, 110, 70), font=F_C)
y += CH + 30
d.rectangle([0, y, COLS * CW, y + 22], fill=(110, 40, 40))
d.text((8, y + 2), '② 画格反推检索 top30（橙框=也在卡片直检 top30 里，重合 %d/30）'
       % ov, fill=(255, 255, 255), font=F_S)
for k, (fn, s) in enumerate(top2):
    c, r = k % COLS, k // COLS
    t = Image.open(H4 + fn).convert('RGB')
    t.thumbnail((CW - 8, CH - 34))
    im.paste(t, (c * CW + 4, y + 26 + r * CH))
    d.rectangle([c * CW + 4, y + 26 + r * CH, c * CW + 4 + t.width,
                 y + 26 + r * CH + t.height],
                outline=(200, 140, 20) if fn in card_top else (110, 40, 40), width=2)
    d.text((c * CW + 4, y + 26 + r * CH + t.height), '%d.%s' % (k + 1, fn[:8]),
           fill=(60, 60, 60), font=F_C)
    d.text((c * CW + 4, y + 26 + r * CH + t.height + 14), '%.3f' % s,
           fill=(120, 120, 120), font=F_C)
im = im.crop((0, 0, COLS * CW, y + 26 + 3 * CH))
im.save(os.path.join(OUT, '明王_画格反推_top30.jpg'), quality=92)
print('-> %s/明王_画格反推_top30.jpg' % OUT)
json.dump({'panel_top40': [pf[i] for i in o[:40]],
           'panel_hit_pages': onp, 'seed': seed,
           'top30': top2, 'same_as_card_top30': ov},
          io.open('data/char_ext/%s_panel.json' % NAME, 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
