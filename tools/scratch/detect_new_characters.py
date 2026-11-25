# -*- coding: utf-8 -*-
"""新角色检测：不用"最大相似度阈值"（会饱和），改用「相对该角色已确认样本分布的百分位」。

思路：对每个角色 p，用它已确认的头图算 SIM[:,p] 的分布；
某张图的 SIM[:,p] 若落在该分布的低位（<5% 分位），说明它"不像 p"；
若它对四个角色都在低位 → 它可能属于四人之外的新角色。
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
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[os.path.basename(en['file'].replace('\\', '/'))] = p
SIM = np.load('data/tmp/proto_sim.npy')          # 3414×4，融合空间相似度（0–2）
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(k): i for i, k in enumerate(heads)}

# 关键修正：相似度最大可到 2.0（两段都完全相同），且**原型与自己是 2.0**，
# 会把参考分布顶高 → 计算时必须排除自身。
proto = json.load(io.open('data/tmp/prototypes.json', encoding='utf-8'))
Xb = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    Xb = np.vstack([Xb, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
Xe = np.load('data/tmp/emb_eva02_r224.npy')
ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
eidx = {k: i for i, k in enumerate(ef)}
norm = lambda A: A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
X = np.hstack([norm(np.array([Xb[idx[h]] for h in heads])),
               norm(np.array([Xe[eidx[h]] for h in heads]))])
P = {p: [hidx[x] for x in proto['prototypes'][p]] for p in PEOPLE}
SIM2 = np.zeros((len(heads), 4))
for c, p in enumerate(PEOPLE):
    for gi in range(len(heads)):
        cand = [q for q in P[p] if q != gi] or P[p]
        SIM2[gi, c] = float(np.max(X[gi] @ X[cand].T))
print('自匹配剔除后：相似度范围 %.3f – %.3f' % (SIM2.min(), SIM2.max()))
SIM = SIM2

# 每个角色：已确认样本的相似度分布
q05 = {}
for c, p in enumerate(PEOPLE):
    idxs = [hidx[f] for f in who if f in hidx and who[f] == p]
    v = SIM[idxs, c]
    q05[p] = float(np.percentile(v, 5))
    print('%s：已确认 %d 张，相似度 p5=%.3f 中位=%.3f p95=%.3f'
          % (p, len(idxs), q05[p], float(np.median(v)), float(np.percentile(v, 95))))

# 每张图：对每个角色的百分位（用已确认样本的经验分布）
emp = {}
for c, p in enumerate(PEOPLE):
    idxs = [hidx[f] for f in who if f in hidx and who[f] == p]
    emp[p] = np.sort(SIM[idxs, c])

pct = np.zeros((len(heads), 4))
for c, p in enumerate(PEOPLE):
    pct[:, c] = np.searchsorted(emp[p], SIM[:, c], side='left') / len(emp[p])
best_pct = pct.max(axis=1)
best_c = pct.argmax(axis=1)
lab_mask = np.array([os.path.basename(h) in who for h in heads])
print('\n=== 全库「相对似然百分位」===')
for thr in (0.02, 0.05, 0.10):
    new = (best_pct < thr) & (~lab_mask)
    print('  最佳百分位 <%.0f%%：%d 张（%.1f%%）判为「不像这四人」'
          % (thr * 100, new.sum(), new.mean() * 100))
    if new.sum():
        cnt = Counter(PEOPLE[int(best_c[i])] for i in np.where(new)[0])
        print('     若被迫归类，会落到：%s' % dict(cnt))
# 已确认样本在这个指标上的表现（自检）
print('  自检：已确认样本被判「不像这四人」的比例 %.1f%%'
      % ((best_pct[lab_mask] < 0.05).mean() * 100))

newc = np.where((best_pct < 0.05) & (~lab_mask))[0]
newc = newc[np.argsort(best_pct[newc])]
print('\n疑似新角色 %d 张，最前 12：%s'
      % (len(newc), ', '.join(os.path.basename(heads[i]) for i in newc[:12])))

# 出对照卡：疑似新角色（每个角色一张参考照）
OUT = 'chars/角色卡'
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
CW, CH = 190, 200
for page in range(0, min(24, len(newc)), 12):
    chunk = newc[page:page + 12]
    im = Image.new('RGB', (5 * CW, len(chunk) * CH + 40), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((8, 8), '疑似新角色（对四人都很不像）｜ 左边待判，右边四张代表照作参照',
           fill=(150, 0, 0), font=F_T)
    for r, i in enumerate(chunk):
        y = 40 + r * CH
        t = Image.open(H4 + os.path.basename(heads[i])).convert('RGB')
        t.thumbnail((CH - 14, CH - 14))
        im.paste(t, (6, y + 4))
        d.rectangle([6, y + 4, 6 + t.width, y + 4 + t.height], outline=(200, 0, 0), width=2)
        d.text((6, y + CH - 26), os.path.basename(heads[i])[:9], fill=(60, 60, 60), font=F_C)
        d.text((6, y + CH - 12), '似然%%%.0f' % (best_pct[i] * 100), fill=(200, 0, 0), font=F_C)
        for c, p in enumerate(PEOPLE):
            x = CW + c * CW
            tp = Image.open(H4 + os.path.basename(heads[P[p][0]])).convert('RGB')
            tp.thumbnail((CH - 14, CH - 14))
            im.paste(tp, (x + 6, y + 4))
            d.rectangle([x + 6, y + 4, x + 6 + tp.width, y + 4 + tp.height],
                        outline=COLOR[p], width=2)
            d.text((x + 6, y + CH - 26), '%s %.0f%%' % (p, pct[i, c] * 100),
                   fill=COLOR[p], font=F_C)
    im.save(os.path.join(OUT, '疑似新角色卡_%d.jpg' % (page // 12 + 1)), quality=90)
json.dump([os.path.basename(heads[i]) for i in newc],
          io.open('data/tmp/new_char_candidates.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('-> chars/角色卡/疑似新角色卡_*.jpg  + data/tmp/new_char_candidates.json')
