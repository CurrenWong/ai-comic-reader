# -*- coding: utf-8 -*-
"""最大非四角色群：用 t=0.14 的稳定群（79 张），另出"粗切(0.18)多出来的"对照页。"""
import io
import json
import os
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
OUT = 'chars/流程抽查'
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    tag_ids.append(r.split(',')[1])
tidx = {t: i for i, t in enumerate(tag_ids)}
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
rows = json.load(io.open('data/tmp/labeled_with_evidence.json', encoding='utf-8'))
cand_files = set(json.load(io.open('data/tmp/new_char_candidates.json', encoding='utf-8')))
cand = [r for r in rows if r['file'] in cand_files and not r['confirmed']]
cpos = {r['file']: i for i, r in enumerate(cand)}
e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
X = np.array([e[idx[H4 + r['file']]] for r in cand])
X = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist

Z = linkage(pdist(X, metric='cosine'), method='average')
lb14 = fcluster(Z, t=0.14, criterion='distance')
lb18 = fcluster(Z, t=0.18, criterion='distance')
g14 = Counter(lb14).most_common(1)[0][0]
g18 = Counter(lb18).most_common(1)[0][0]
A = [cand[i]['file'] for i in range(len(cand)) if lb14[i] == g14]
B = [cand[i]['file'] for i in range(len(cand)) if lb18[i] == g18]
print('t=0.14 最大群 %d 张；t=0.18 最大群 %d 张（后者包含前者：%s）'
      % (len(A), len(B), set(A) <= set(B)))
extra = [x for x in B if x not in set(A)]
print('粗切多出来的：%d 张' % len(extra))

# 族群内聚性：群内平均相似度 vs 池子整体
allX = X
iA = [i for i in range(len(cand)) if lb14[i] == g14]
sub = allX[iA]
inter = (sub @ sub.T)[np.triu_indices(len(sub), 1)].mean()
base = (allX @ allX.T)[np.triu_indices(len(allX), 1)].mean()
print('群内平均相似度 %.3f vs 池子整体 %.3f（差 %.3f，越大说明这群越"抱团"）'
      % (inter, base, inter - base))

# 标签特征
EV = ['black_hair', 'male_focus', 'short_hair', 'long_hair', 'colored_skin', 'beard',
      'mustache', 'animal_ears', 'blue_eyes', 'green_eyes', 'red_eyes', 'brown_eyes',
      'purple_eyes', 'earring', 'hair_bun', 'ponytail', 'fangs', 'headband',
      'hair_ribbon', 'grey_hair', 'white_hair', 'cat_ears', 'older']
for nm, files in [('A 组(t=0.14,%d张)' % len(A), A), ('B-A 多出的(%d张)' % len(extra), extra)]:
    tm = P[[hidx[x] for x in files]].mean(axis=0)
    tops = sorted(((t, float(tm[tidx[t]])) for t in EV if t in tidx),
                  key=lambda z: -z[1])[:6]
    print('  %s 标签：%s' % (nm, '、'.join('%s %.2f' % (k, v) for k, v in tops)))

# 出图
def sheet(files, path, title, sub):
    COLS, ROWS_N, CW, CH = 6, 5, 200, 252
    im = Image.new('RGB', (COLS * CW, ROWS_N * CH + 60), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 40], fill=(110, 40, 130))
    d.text((10, 6), title, fill=(255, 255, 255), font=F_T)
    d.text((10, 42), sub, fill=(110, 40, 130), font=F_S)
    cen = X[[cpos[x] for x in files]].mean(0)
    cen = cen / (np.linalg.norm(cen) + 1e-9)
    s = sorted(((float(X[cpos[x]] @ cen), x) for x in files), reverse=True)
    step = max(1, len(s) // 30)
    picked = s[::step][:30]
    for k, (sm, fn) in enumerate(picked):
        x, y = (k % COLS) * CW, 60 + (k // COLS) * CH
        t = Image.open(H4 + fn).convert('RGB')
        t.thumbnail((CW - 14, 168))
        im.paste(t, (x + 7, y + 2))
        d.rectangle([x + 7, y + 2, x + 7 + t.width, y + 2 + t.height],
                    outline=(110, 40, 130), width=2)
        ty = y + 172
        d.text((x + 7, ty), fn[:13], fill=(70, 70, 70), font=F_C)
        d.text((x + 7, ty + 16), '群内相似 %.3f' % sm, fill=(110, 40, 130), font=F_C)
    im.save(path, quality=92)
    print('  -> %s（%d 张里取样 %d 张）' % (path, len(files), len(picked)))


sheet(A, os.path.join(OUT, '非四角色最大群_A组.jpg'),
      '非四角色最大群（t=0.14，共 %d 张）— 均匀取样 30 张' % len(A),
      '内聚性 %.3f（池子整体 %.3f）｜ 请判断：这 30 张是不是同一个角色？' % (inter, base))
if extra:
    sheet(extra[:72], os.path.join(OUT, '非四角色最大群_多出的.jpg'),
          '粗切(t=0.18)比上面多出来的 %d 张 — 请判断是否同一角色' % len(extra),
          '若与 A 组明显不同人，说明粗切把两个角色并了')
json.dump({'A': len(A), 'B': len(B), 'extra': len(extra), 'cohesion': float(inter),
           'pool_base': float(base), 'A_files': A},
          io.open('data/tmp/largest_new_char.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
