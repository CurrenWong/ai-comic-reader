# -*- coding: utf-8 -*-
"""① 每角色挑 30 张「系统判对但未确认」（综合分最高）
   ② 未标注里出现最多的非四角色：对"不似四人"的池子内部聚类，取最大群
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
CHAR_TAGS = {'清凝': ['black_hair', 'hair_ribbon'],
             '老君': ['headband', 'hair_bun', 'grey_eyes'],
             '无限': ['yellow_eyes', 'green_eyes'],
             '玄离': ['purple_eyes', 'red_eyes', 'fangs']}
OUT = 'chars/流程抽查'
os.makedirs(OUT, exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)

heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
rows = json.load(io.open('data/tmp/labeled_with_evidence.json', encoding='utf-8'))
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    tag_ids.append(r.split(',')[1])
tidx = {t: i for i, t in enumerate(tag_ids)}
clf_pred = np.load('data/tmp/pred_fused.npy')
clf_conf = np.load('data/tmp/pred_conf.npy')

# 特征（聚类用 SigLIP-B，因为只有它的空间能聚类）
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

for r in rows:
    gi = hidx[r['file']]
    r['clf'] = str(clf_pred[gi])
    r['clf_conf'] = float(clf_conf[gi])
    r['support'] = max(float(P[gi, tidx[t]]) for t in CHAR_TAGS[r['label']] if t in tidx)
    # 综合分：margin 为主 + 分类器一致 + 证据够
    r['score'] = (r['margin'] * 100
                  + (10 if r['clf'] == r['label'] else 0)
                  + min(r['support'], 1.0) * 5)

print('=== ① 每角色 30 张「系统判对但未确认」 ===')
for p in PEOPLE:
    pool = [r for r in rows if r['label'] == p and not r['confirmed']
            and r['clf'] == p and r['margin'] >= 0.12]
    pool.sort(key=lambda r: -r['score'])
    sel = pool[:30]
    print('  %s：候选 %d 张（margin≥0.12 且分类器同意），取综合分前 %d'
          % (p, len(pool), len(sel)))
    COLS, ROWS_N, CW, CH = 6, 5, 200, 252
    im = Image.new('RGB', (COLS * CW, ROWS_N * CH + 60), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 40], fill=COLOR[p])
    d.text((10, 6), '「%s」系统判对但未确认 · 综合分最高 30 张（margin≥0.12 且分类器同意）'
           % p, fill=(255, 255, 255), font=F_T)
    d.text((10, 42), '每格：文件名 / margin / 标签支撑度 / 综合分 ｜ '
           '这一批是"最该直接采信"的样本', fill=(150, 0, 0), font=F_S)
    for k, r in enumerate(sel):
        x, y = (k % COLS) * CW, 60 + (k // COLS) * CH
        t = Image.open(H4 + r['file']).convert('RGB')
        t.thumbnail((CW - 14, 168))
        im.paste(t, (x + 7, y + 2))
        d.rectangle([x + 7, y + 2, x + 7 + t.width, y + 2 + t.height],
                    outline=COLOR[p], width=2)
        ty = y + 172
        d.text((x + 7, ty), r['file'][:13], fill=(70, 70, 70), font=F_C)
        d.text((x + 7, ty + 16), 'margin %.3f' % r['margin'], fill=(90, 90, 90),
               font=F_C)
        d.text((x + 7, ty + 32), '支撑 %.2f  分 %.0f' % (r['support'], r['score']),
               fill=(40, 110, 60), font=F_C)
    im.save(os.path.join(OUT, '系统判对_%s_30张.jpg' % p), quality=92)

# ---------- ② 非四角色里最多的那个 ----------
cand_files = [os.path.basename(x) for x in json.load(
    io.open('data/tmp/new_char_candidates.json', encoding='utf-8'))]
cand = [r for r in rows if r['file'] in set(cand_files) and not r['confirmed']]
print('\n=== ② "不似四人"池子：%d 张（已确认的已剔除）===' % len(cand))
cidx = [hidx[r['file']] for r in cand]
X = Xb[cidx]
X = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist

Z = linkage(pdist(X, metric='cosine'), method='average')
best = None
print('  阈值扫描（看最大群有多大、是否稳定）：')
for t in (0.10, 0.12, 0.14, 0.16, 0.18):
    lb = fcluster(Z, t=t, criterion='distance')
    sizes = sorted(Counter(lb).values(), reverse=True)
    print('    t=%.2f → 群数 %4d，最大群 %4d，前五 %s'
          % (t, len(sizes), sizes[0], sizes[:5]))
    if 60 <= sizes[0] <= 400:
        best = (t, lb, sizes)
if best is None:
    t, lb, sizes = 0.14, fcluster(Z, t=0.14, criterion='distance'), None
else:
    t, lb, sizes = best
print('  采用 t=%.2f' % t)
sizes = Counter(lb)
big = sizes.most_common(6)
print('  最大的 6 个群：%s' % big)
# 最大群的特征标签
top_gid = big[0][0]
members = [cand[i] for i in range(len(cand)) if lb[i] == top_gid]
tagmean = P[[hidx[r['file']] for r in members]].mean(axis=0)
EV = ['earring', 'dark_skin', 'colored_skin', 'black_hair', 'long_hair', 'short_hair',
      'blue_eyes', 'green_eyes', 'red_eyes', 'brown_eyes', 'purple_eyes', 'grey_eyes',
      'hair_bun', 'ponytail', 'braid', 'male_focus', 'gray_hair', 'white_hair',
      'blonde_hair', 'fangs', 'animal_ears', 'cat_ears', 'beard', 'mustache',
      'headband', 'hair_ribbon', 'older', 'child']
tops = sorted(((tag_ids[tidx[c]], float(tagmean[tidx[c]])) for c in EV if c in tidx),
              key=lambda z: -z[1])[:10]
print('  最大群（%d 张）的标签特征 top10：' % len(members))
for k, v in tops:
    print('    %-16s %.3f' % (k, v))

# 取 30 张：按到群中心的相似度均匀取样（覆盖多样性）
cen = X[[i for i in range(len(cand)) if lb[i] == top_gid]].mean(0)
cen = cen / (np.linalg.norm(cen) + 1e-9)
sims = [(float(X[i] @ cen), cand[i]['file']) for i in range(len(cand))
        if lb[i] == top_gid]
sims.sort(key=lambda z: -z[0])
step = max(1, len(sims) // 30)
picked = sims[::step][:30]
COLS, ROWS_N, CW, CH = 6, 5, 200, 252
im = Image.new('RGB', (COLS * CW, ROWS_N * CH + 60), (255, 255, 255))
d = ImageDraw.Draw(im)
d.rectangle([0, 0, COLS * CW, 40], fill=(110, 40, 130))
d.text((10, 6), '非四角色里最大的群：%d 张（本页均匀取样 30 张）'
       % len(members), fill=(255, 255, 255), font=F_T)
d.text((10, 42), '标签特征 top：%s ｜ 若这 30 张是同一个角色，请给他起个名'
       % '、'.join('%s %.2f' % (k, v) for k, v in tops[:5]), fill=(110, 40, 130),
       font=F_S)
for k, (s, fn) in enumerate(picked):
    x, y = (k % COLS) * CW, 60 + (k // COLS) * CH
    t = Image.open(H4 + fn).convert('RGB')
    t.thumbnail((CW - 14, 168))
    im.paste(t, (x + 7, y + 2))
    d.rectangle([x + 7, y + 2, x + 7 + t.width, y + 2 + t.height],
                outline=(110, 40, 130), width=2)
    ty = y + 172
    d.text((x + 7, ty), fn[:13], fill=(70, 70, 70), font=F_C)
    d.text((x + 7, ty + 16), '群内相似度 %.3f' % s, fill=(110, 40, 130), font=F_C)
im.save(os.path.join(OUT, '非四角色最大群_30张.jpg'), quality=92)
json.dump({'top_group_size': len(members),
           'groups': [[int(g), int(n)] for g, n in big],
           'tags': [[k, v] for k, v in tops],
           'files': [fn for _, fn in picked]},
          io.open('data/tmp/largest_new_char.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> %s/系统判对_*_30张.jpg（4 张）、非四角色最大群_30张.jpg' % OUT)
