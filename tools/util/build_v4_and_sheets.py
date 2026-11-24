# -*- coding: utf-8 -*-
"""v4 定稿 + 按判定分组的核对图。

- v4：t=0.16 + 融合判定拆分(conf=0.40, 少数组≥2 张即拆出) → 423 簇、冲突簇 0
- 出图：**每个判定组单独一张图**（簇号保留在文件名/标题里），
  这样"一个簇里有几种人"直接可见，且你可以逐组回答。
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
COLOR = {'清凝': (30, 100, 220), '老君': (200, 40, 40),
         '无限': (20, 150, 90), '玄离': (130, 60, 190)}
T, CONF, MIN_ABS = 0.16, 0.40, 2
COLS = 12
PER = COLS * 6
CELL = 150
OUT = 'chars/头图聚类/v4'
os.makedirs(OUT, exist_ok=True)
F_TITLE = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
F_CAP = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_BADGE = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
F_HEAD = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)

# ---------- 1. 载入 ----------
e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
Xb = np.array([e[idx[k]] for k in heads])
pred = np.load('data/tmp/pred_fused.npy')
confa = np.load('data/tmp/pred_conf.npy')
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = en['file'].replace('\\', '/')
        if k in idx:
            who[k] = p

from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist

anchors = [en['file'].replace('\\', '/') for p in PEOPLE
           for en in final['person'][p]['entries']
           if en['source'] in ('确认图(679ac59种子)', '用户点名(heads_v4)')]
norm = lambda X: X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
Z = norm(np.vstack([Xb, np.array([e[idx[k]] for k in anchors])]))
N = len(heads)
Zl = linkage(pdist(Z, metric='cosine'), method='average')
l0 = fcluster(Zl, t=T, criterion='distance')[:N]

lnew = l0.copy()
nxt = int(l0.max()) + 1
for c in sorted(set(l0)):
    idxs = [i for i in range(N) if lnew[i] == c]
    if len(idxs) < 2:
        continue
    hi = [i for i in idxs if confa[i] >= CONF]
    cnt = Counter(pred[i] for i in hi)
    if len(cnt) < 2:
        continue
    keep = {k for k, v in cnt.items() if v >= MIN_ABS}
    if len(keep) < 2:
        continue
    keepcnt = {k: cnt[k] for k in keep}
    main = max(keep, key=lambda k: keepcnt[k])
    buckets = defaultdict(list)
    for i in idxs:
        if confa[i] >= CONF and pred[i] in keep and pred[i] != main:
            buckets[pred[i]].append(i)
    for p_, mem in buckets.items():
        for i in mem:
            lnew[i] = nxt
        nxt += 1

cl = defaultdict(list)
for i in range(N):
    cl[lnew[i]].append(i)
order = sorted(cl.items(), key=lambda kv: (-len(kv[1]), kv[0]))
out = {'version': 'v4_t016_groupsplit', 'created': '2026-11-23',
       'method': '层次聚类(cosine,average) t=0.16 + SigLIP-B⊕EVA02-r224 融合判定'
                 '拆分(置信门0.40, 少数标签组≥2张即拆出)',
       'note': '新编号空间；与旧1458簇、v2(489)、v3(408) 均不兼容',
       'n_clusters': len(order), 'clusters': {}}
for k, (old, mem) in enumerate(order, start=1):
    votes = Counter(pred[i] for i in mem)
    groups = {}
    for p_ in PEOPLE:
        g = [i for i in mem if pred[i] == p_]
        if g:
            groups[p_] = len(g)
    lm = [who.get(heads[i]) for i in mem if who.get(heads[i])]
    out['clusters'][str(k)] = {
        'size': len(mem),
        'files': [heads[i].replace(H4, '') for i in mem],
        'auto_label': votes.most_common(1)[0][0],
        'auto_votes': dict(votes),
        'groups': groups,
        'n_groups': len(groups),
        'auto_conf': round(float(np.mean([confa[i] for i in mem])), 3),
        'confirmed_label': Counter(lm).most_common(1)[0][0] if lm else None,
        'confirmed_n': len(lm),
    }
json.dump(out, io.open('data/clusters/heads_v4_t016_groupsplit.json', 'w',
                        encoding='utf-8'), ensure_ascii=False, indent=1)

tv = {'version': 'truth_v4', 'created': '2026-11-23', 'clusters': {}}
file2c = {x: cid for cid, c in out['clusters'].items() for x in c['files']}
clt = defaultdict(list)
lost = []
for f_, p in who.items():
    cid = file2c.get(os.path.basename(f_))
    if cid is None:
        lost.append(os.path.basename(f_))
    else:
        clt[cid].append(p)
conflicts = []
for cid in out['clusters']:
    cnt = Counter(clt.get(cid, []))
    tv['clusters'][cid] = {'label': cnt.most_common(1)[0][0] if cnt else None,
                           'confirmed_n': len(cnt),
                           'votes': dict(cnt), 'conflict': len(cnt) > 1}
    if len(cnt) > 1:
        conflicts.append(cid)
json.dump(tv, io.open('data/truth_v4.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('v4：%d 簇，真值迁移 %d 条（未匹配 %d = 上传参考图），冲突簇 %d'
      % (len(order), len(who) - len(lost), len(lost), len(conflicts)))

# ---------- 2. 按判定分组出图 ----------
confirmed = {os.path.basename(x) for x in
             [f for f in who]}
man = []


def render(cid, c, label, files, gidxs):
    votes = c['auto_votes']
    lab_votes = ' '.join('%s%d' % (k, v) for k, v in
                         sorted(votes.items(), key=lambda kv: -kv[1]))
    n_groups = c['n_groups']
    head = ('v4 簇 #%s ｜ 簇共 %d 张 ｜ 本组判定「%s」%d 张 ｜ 簇内判定 %s ｜ %s'
            % (cid, c['size'], label, len(files), lab_votes,
               '该簇含 %d 种判定，请分别回答' % n_groups if n_groups > 1
               else '单一判定'))
    per_page = PER
    n_pages = max(1, (len(files) + per_page - 1) // per_page)
    for i in range(n_pages):
        chunk = files[i * per_page:(i + 1) * per_page]
        chunk_g = gidxs[i * per_page:(i + 1) * per_page]
        rows_n = (len(chunk) + COLS - 1) // COLS
        im = Image.new('RGB', (COLS * CELL, rows_n * (CELL + 36) + 58), (255, 255, 255))
        d = ImageDraw.Draw(im)
        d.text((6, 4), head, fill=(150, 0, 0), font=F_TITLE)
        d.text((6, 24), '第 %d/%d 页 第 %d–%d 张 共 %d 张'
               % (i + 1, n_pages, i * per_page + 1, i * per_page + len(chunk),
                  len(files)), fill=(90, 90, 90), font=F_CAP)
        # 组色带
        d.rectangle([0, 40, COLS * CELL, 56], fill=COLOR.get(label, (120, 120, 120)))
        d.text((6, 41), '▼ 本组判定：%s ｜ %d 张 ｜ 平均置信 %.2f'
               % (label, len(files), float(np.mean([confa[j] for j in gidxs]))),
               fill=(255, 255, 255), font=F_HEAD)
        for k, (f_, j) in enumerate(zip(chunk, chunk_g)):
            x, y = (k % COLS) * CELL, 58 + (k // COLS) * (CELL + 36)
            t = Image.open(H4 + f_).convert('RGB')
            t.thumbnail((CELL - 6, CELL - 6))
            im.paste(t, (x + 3, y + 2))
            low = confa[j] < 0.5
            col = (130, 130, 130) if low else COLOR.get(label, (120, 120, 120))
            if f_ in confirmed:
                d.rectangle([x + 3, y + 2, x + 3 + t.width, y + 2 + t.height],
                            outline=(0, 170, 0), width=3)
            d.rectangle([x + 3, y + 2, x + 3 + 34, y + 20], fill=col)
            d.text((x + 8, y + 3), '?' if low else label[0], fill=(255, 255, 255),
                   font=F_BADGE)
            d.text((x + 40, y + 3), '%.2f' % confa[j], fill=col, font=F_BADGE)
            d.text((x + 3, y + CELL + 4), os.path.basename(f_)[:9], fill=(90, 90, 90),
                   font=F_CAP)
            d.text((x + 3, y + CELL + 18), ('低·' if low else '') + label,
                   fill=col, font=F_CAP)
        base = os.path.join(OUT, '簇%04d_%s_%d张' % (int(cid), label, len(files)))
        path = base + '.jpg' if n_pages == 1 else '%s_p%d.jpg' % (base, i + 1)
        im.save(path, quality=90)
        man.append({'cluster': cid, 'label': label, 'n': len(files), 'pages': n_pages,
                    'path': path, 'n_groups': n_groups, 'cluster_size': c['size']})


for cid, c in out['clusters'].items():
    if c['size'] < 6:
        continue
    # 按判定分组（注意：pred/confa 用全局下标，files 用簇内位置）
    members = cl[order[int(cid) - 1][0]]
    pairs = sorted(zip(c['files'], members), key=lambda z: -confa[z[1]])
    by_label = defaultdict(list)
    for f_, gi in pairs:
        by_label[pred[gi]].append((f_, gi))
    for label, items in by_label.items():
        files = [x[0] for x in items]
        gidxs = [x[1] for x in items]
        render(cid, c, label, files, gidxs)

print('出图 %d 张（簇数 ≥6）' % len(man))
json.dump(man, io.open('data/tmp/v4_sheets.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
mixed = [m for m in man if m['n_groups'] > 1]
print('其中多判定簇的图 %d 张' % len(mixed))
for m in man[:15]:
    print('   簇%-4s 判定%-3s %4d 张 → %s' % (m['cluster'], m['label'], m['n'],
                                             os.path.basename(m['path'])))
