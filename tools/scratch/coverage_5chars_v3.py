# -*- coding: utf-8 -*-
"""v3：修 LOO 自匹配 bug + 跨模型投票 + 名单级统计 + 抽样接触印像（眼睛验精度）。"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageOps, ImageDraw

os.chdir(r'D:\Project\AI_comic_reader')
PERSONS = ['清凝', '老君', '无限', '玄离', '明王']
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
files = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
idx = {f: i for i, f in enumerate(files)}
anchor_idx = defaultdict(list)
for p in PERSONS:
    for e in T['person'][p]['entries']:
        if e['file'] in idx:
            anchor_idx[p].append(idx[e['file']])
is_anchor = np.zeros(len(files), bool)
for p in PERSONS:
    for i in anchor_idx[p]:
        is_anchor[i] = True
anchor_of = {}
for p in PERSONS:
    for i in anchor_idx[p]:
        anchor_of[i] = p

EMB = {'siglip': np.load('data/tmp/emb_siglipbasepatch16224.npy'),
       'clip': np.load('data/tmp/emb_clipvitbasepatch32.npy'),
       'dino': np.load('data/tmp/emb_dinov2small.npy')}

pred = {}
for model in ['siglip', 'clip', 'dino']:
    X = EMB[model]
    sims = np.stack([(X @ X[anchor_idx[p]].T).max(axis=1) for p in PERSONS], 1)
    o = np.argsort(-sims, 1)
    top1 = o[:, 0]
    best = sims[np.arange(len(files)), top1]
    margin = best - sims[np.arange(len(files)), o[:, 1]]

    # 留一正确率（排除自己！）
    rec = {}
    for p in PERSONS:
        ids = anchor_idx[p]
        ok = 0
        for i in ids:
            cand = {}
            for q in PERSONS:
                pool = [j for j in anchor_idx[q] if not (q == p and j == i)]
                cand[q] = float((X[i] @ X[pool].T).max()) if pool else -1
            ok += (max(cand, key=cand.get) == p)
        rec[p] = ok / max(1, len(ids))

    loo_same = []
    for p in PERSONS:
        for i in anchor_idx[p]:
            others = [j for j in anchor_idx[p] if j != i]
            if others:
                loo_same.append(float((X[i] @ X[others].T).max()))
    floor = float(np.percentile(loo_same, 10))
    sel = (best >= floor) & (margin >= 0.01)
    pred[model] = dict(top1=top1, best=best, margin=margin, sel=sel, floor=floor, rec=rec)
    print('%s: floor=%.3f  留一召回 %s' %
          (model, floor, ' '.join('%s=%.0f%%' % (p, 100 * rec[p]) for p in PERSONS)))

S, C, D = pred['siglip'], pred['clip'], pred['dino']
lab = {m: np.array([PERSONS[i] for i in pred[m]['top1']]) for m in pred}

# ---- 跨模型投票：三人中≥2 票且 SigLIP 门限通过 ----
votes = np.stack([lab['siglip'], lab['clip'], lab['dino']])
agree = []
for i in range(len(files)):
    c = Counter(votes[:, i])
    top, n = c.most_common(1)[0]
    agree.append((top, n))
agree = np.array([a[0] for a in agree]), np.array([a[1] for a in agree])
strong = (agree[1] >= 2) & S['sel']
print('\n跨模型≥2票 且 SigLIP 过门限：%d 张 = %.1f%%' % (strong.sum(), 100 * strong.mean()))
for p in PERSONS:
    print('   %-4s %4d' % (p, int((agree[0] == p)[strong].sum())))
print('   三模型全一致：%d 张 = %.1f%%' % (int((agree[1] == 3).sum()), 100 * (agree[1] == 3).mean()))
print('   单模型独断（其余两票不同）：%d 张' % int(((agree[1] == 1) & S['sel']).sum()))

# 与真值表交叉核对：非锚点里被投票认出来的，算“新增认识”
new_hits = [(files[i], agree[0][i], float(S['best'][i])) for i in np.where(strong)[0]
            if not is_anchor[i]]
print('   其中非锚点（真值表外新认出）：%d 张' % len(new_hits))

# ---- 名单级 ----
print('\n---- 名单级 ----')
ow = json.load(io.open('data/tmp/ocr_words.json', encoding='utf-8'))
names = ow['names']
ALIAS = {'清凝': ['清凝', '李清凝', '小清凝'], '老君': ['老君'], '无限': ['无限'],
         '玄离': ['玄离', '狗哥'], '明王': ['明王']}
ours = {k: sum(names.get(a, 0) for a in v) for k, v in ALIAS.items()}
named = {k: v for k, v in names.items() if v >= 2}
tot = sum(named.values())
print('  具名候选（≥2 次）：%d 个 / 共 %d 次提及' % (len(named), tot))
for k, v in ours.items():
    print('   %-4s %3d 次 (%.1f%%)' % (k, v, 100 * v / tot))
print('  五人合计 %d 次 = %.1f%% 的具名提及' % (sum(ours.values()), 100 * sum(ours.values()) / tot))
others = sorted(((v, k) for k, v in named.items()
                 if k not in sum(ALIAS.values(), [])), reverse=True)[:15]
print('  其余高频名：', '  '.join('%s:%d' % (k, v) for v, k in others))

# ---- 抽样接触印像（眼睛验精度）----
rng = np.random.RandomState(7)
rows = []
for p in PERSONS:
    cand = [i for i in np.where(strong)[0] if agree[0][i] == p and not is_anchor[i]]
    if len(cand) < 6:
        cand += [i for i in np.where(strong)[0] if agree[0][i] == p]
    pick = rng.choice(cand, 6, replace=False) if len(cand) >= 6 else cand
    rows.append((p, [files[i] for i in pick]))
unk = [i for i in np.where(~strong)[0]]
rows.append(('未知', [files[i] for i in rng.choice(unk, 6, replace=False)]))

C_, R_ = 150, 6
sheet = Image.new('RGB', (C_ * 6, C_ * R_ + 26 * R_), 'white')
d = ImageDraw.Draw(sheet)
manifest = []
for r, (p, fl) in enumerate(rows):
    d.text((6, r * (C_ + 26) + 4), 'row%d  %s' % (r + 1, p.encode('ascii', 'replace')
          .decode()), fill='black')
    for c, f in enumerate(fl):
        try:
            im = Image.open(f).convert('RGB')
            im = ImageOps.fit(im, (C_ - 6, C_ - 6))
            sheet.paste(im, (c * C_ + 3, r * (C_ + 26) + 24))
        except Exception as e:
            d.text((c * C_ + 6, r * (C_ + 26) + 30), 'ERR', fill='red')
        manifest.append({'row': r + 1, 'char': p, 'file': f,
                         'page': os.path.basename(f).split('_')[0]})
sheet.save('data/tmp/spotcheck.jpg', quality=88)
json.dump(manifest, io.open('data/tmp/spotcheck.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n接触印像 data/tmp/spotcheck.jpg 已生成（6 行：清凝/老君/无限/玄离/明王/未知）')

json.dump({'agree_cover': float(strong.mean()),
           'strong_n': int(strong.sum()),
           'dist': {p: int((agree[0] == p)[strong].sum()) for p in PERSONS},
           'unanimous': int((agree[1] == 3).sum()),
           'new_outside_truth': len(new_hits),
           'loo_recall': {m: pred[m]['rec'] for m in pred},
           'named': {'distinct': len(named), 'mentions': tot,
                     'ours': ours, 'ours_total': sum(ours.values())}},
          io.open('data/tmp/coverage_5chars.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
