# -*- coding: utf-8 -*-
"""未知池"相似脸相邻"排序分页（seriation）：
- 按密度模式排序（最密集、最常出现的脸在前）
- 模式内部用最近邻路径排序 → 同一个人的图会连续出现，边界一眼可见
- 每页 72 张，页眉写清：模式编号 / 该模式张数 / 本页范围 / 属性线索
"""
import io
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
OUT = 'chars/未知池排序'
os.makedirs(OUT, exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)

heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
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
X = np.hstack([norm(Xb), norm(Xe)])
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    tag_ids.append(r.split(',')[1])
tidx = {t: i for i, t in enumerate(tag_ids)}

modes = json.load(io.open('data/tmp/modes.json', encoding='utf-8'))
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = os.path.basename(en['file'].replace('\\', '/'))
        if k in hidx:
            who[k] = p
pool = [x for x in json.load(io.open('data/tmp/new_char_candidates.json',
                                     encoding='utf-8')) if x not in who]
used = set()
ordered = []          # (mode_idx, [(file, sim_to_center)])
for k, m in enumerate(modes, 1):
    files = [x for x in m['files'] if x not in used]
    if len(files) < 5:
        continue
    used.update(files)
    Z = X[[hidx[x] for x in files]]
    cen = Z.mean(0)
    cen = cen / (np.linalg.norm(cen) + 1e-9)
    # 最近邻路径：从最典型的开始，每次跳最近的未访问点
    start = int(np.argmax(Z @ cen))
    path = [start]
    unvis = set(range(len(files))) - {start}
    while unvis:
        last = path[-1]
        nxt = max(unvis, key=lambda j: float(X[hidx[files[last]]] @ X[hidx[files[j]]]))
        path.append(nxt)
        unvis.discard(nxt)
    ordered.append((k, m['n'], float(m['cohesion']),
                    [(files[j], float(X[hidx[files[j]]] @ cen)) for j in path]))
rest = [x for x in pool if x not in used]
if rest:
    ordered.append((0, len(rest), 0.0, [(x, 0.0) for x in rest]))
print('模式 %d 组（含未覆盖 %d 张），共 %d 张'
      % (len(ordered), len(rest), sum(len(o[3]) for o in ordered)))

EV = ['colored_skin', 'male_focus', 'mustache', 'beard', 'hat', 'hair_bun',
      'animal_ears', 'ponytail', 'japanese_clothes', 'long_hair', 'short_hair',
      'black_hair', 'closed_eyes', 'old_man', 'headband', 'glasses']
COLS, ROWS_N, CW, CH = 12, 6, 130, 150
PER = COLS * ROWS_N
page = 0
index = []


def mode_tags(files):
    tm = P[[hidx[x] for x in files]].mean(axis=0)
    return sorted(((t, float(tm[tidx[t]])) for t in EV if t in tidx),
                  key=lambda z: -z[1])[:5]


def render(items, title, sub, path):
    """items = [(file, sim, mode_id, mode_label)]，一页 72 张"""
    rows_n = (len(items) + COLS - 1) // COLS
    im = Image.new('RGB', (COLS * CW, rows_n * (CH + 20) + 58), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 42], fill=(30, 50, 90))
    d.text((8, 5), title, fill=(255, 255, 255), font=F_T)
    d.text((8, 26), sub, fill=(210, 225, 255), font=F_S)
    for j, (fn, sm, mid, mlab) in enumerate(items):
        x, y = (j % COLS) * CW, 58 + (j // COLS) * (CH + 20)
        t = Image.open(H4 + fn).convert('RGB')
        t.thumbnail((CW - 6, CH - 6))
        im.paste(t, (x + 3, y + 1))
        first = (j == 0) or (items[j - 1][2] != mid)
        d.rectangle([x + 3, y + 1, x + 3 + t.width, y + 1 + t.height],
                    outline=(200, 60, 60) if first else (180, 190, 205),
                    width=2 if first else 1)
        d.text((x + 3, y + CH - 2), fn[:11], fill=(90, 90, 90), font=F_C)
    im.save(path, quality=88)


# 大模式（≥40 张）独立分页；小模式合并
big = [o for o in ordered if len(o[3]) >= 40]
small = [o for o in ordered if len(o[3]) < 40]
for k, n_all, coh, seq in big:
    files = [s[0] for s in seq]
    tops = mode_tags(files)
    for i in range(0, len(files), PER):
        chunk = seq[i:i + PER]
        page += 1
        items = [(fn, sm, k, str(k)) for fn, sm in chunk]
        p = os.path.join(OUT, '未知池_第%02d页.jpg' % page)
        render(items,
               '未知池排序 第 %d 页 ｜ 模式 %s（%d 张，内聚 %.2f）｜ 本页 第 %d–%d 张'
               % (page, k, n_all, coh, i + 1, i + len(chunk)),
               '属性线索：%s ｜ 相邻的图相似（同一人的图连着）；**红框=新模式的开始**'
               % '、'.join('%s %.2f' % (t, v) for t, v in tops), p)
        index.append({'page': page, 'mode': k, 'mode_n': n_all, 'coh': coh,
                      'range': [i + 1, i + len(chunk)], 'path': p, 'tags': tops})

buf = []
for k, n_all, coh, seq in small:
    buf += [(fn, sm, k, str(k)) for fn, sm in seq]
for i in range(0, len(buf), PER):
    chunk = buf[i:i + PER]
    page += 1
    mids = []
    for _, _, mid, _ in chunk:
        if not mids or mids[-1] != mid:
            mids.append(mid)
    p = os.path.join(OUT, '未知池_第%02d页.jpg' % page)
    render(chunk, '未知池排序 第 %d 页 ｜ 小模式合并（模式 %s）｜ 本页 第 %d–%d 张'
           % (page, ','.join(str(x) for x in mids), i + 1, i + len(chunk)),
           '每个红框 = 一个新模式的开始（该模式内部已按相似度排序）', p)
    index.append({'page': page, 'mode': 'small:' + ','.join(str(x) for x in mids),
                  'range': [i + 1, i + len(chunk)], 'path': p, 'tags': []})

print('共 %d 页 -> %s' % (page, OUT))
json.dump(index, io.open('data/tmp/pool_pages.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
