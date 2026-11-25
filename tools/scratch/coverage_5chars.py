# -*- coding: utf-8 -*-
"""用现在这五个角色（清凝/老君/无限/玄离/明王）能认出多少比例的人。

三个口径同时算：
  ① 人头图级：3414 张头图里，有多少能高置信归到 5 个角色之一
  ② 面板级：4274 个面板里，页面含这 5 人的比例
  ③ 名单级：全书 OCR 词频里，这 5 人的名字占多少（角色个数 / 出场次数）
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
PERSONS = ['清凝', '老君', '无限', '玄离', '明王']

# ---------- 载入三种模型的头图嵌入 ----------
files = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
idx = {f: i for i, f in enumerate(files)}
EMB = {
    'siglip': np.load('data/tmp/emb_siglipbasepatch16224.npy'),
    'clip': np.load('data/tmp/emb_clipvitbasepatch32.npy'),
    'dino': np.load('data/tmp/emb_dinov2small.npy'),
}

# ---------- 每角色的锚点 ----------
anchor_idx = defaultdict(list)
for p in PERSONS:
    for e in T['person'][p]['entries']:
        if e['file'] in idx:
            anchor_idx[p].append(idx[e['file']])
anchor_set = set()
for p in PERSONS:
    anchor_set.update(anchor_idx[p])
print('锚点：' + '  '.join('%s=%d' % (p, len(anchor_idx[p])) for p in PERSONS)
      + '  (合计 %d，库内共 %d 张头图)' % (len(anchor_set), len(files)))

report = {}

for model in ['siglip', 'clip', 'dino']:
    X = EMB[model]
    A = {p: X[anchor_idx[p]] for p in PERSONS}
    # 每张头图对每角色的最大相似度
    sims = np.zeros((len(files), len(PERSONS)), dtype='float32')
    for j, p in enumerate(PERSONS):
        sims[:, j] = (X @ A[p].T).max(axis=1)
    order = np.argsort(-sims, axis=1)
    top1 = order[:, 0]
    best = sims[np.arange(len(files)), top1]
    second = sims[np.arange(len(files)), order[:, 1]]
    margin = best - second
    is_anchor = np.zeros(len(files), bool)
    for p in PERSONS:
        for i in anchor_idx[p]:
            is_anchor[i] = True

    print('\n=========== %s ===========' % model.upper())
    # 阈值扫描：覆盖率 与 命中率（被归类的图里，有多少确实是该角色的锚点）
    print('  阈值   覆盖(全部3414)  覆盖(非锚点3221)  其中命中锚点  精确率  覆盖页数')
    for th in [0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70]:
        sel = best >= th
        sel_anchor = sel & is_anchor
        non = sel & ~is_anchor
        hit = 0
        for i in np.where(non)[0]:
            p = PERSONS[top1[i]]
            hit += 1 if idx[files[i]] in anchor_idx[p] else 0
        # （对非锚点图没有真值，hit 恒为 0；改用「margin 干净度」评估）
        pages = set()
        for i in np.where(sel)[0]:
            b = os.path.basename(files[i])
            pages.add(b.split('_')[0])
        print('  %.2f    %5.1f%%         %5.1f%%            %4d        --      %4d 页'
              % (th, 100 * sel.mean(), 100 * non.mean(), int(sel_anchor.sum()), len(pages)))

    # 留一：锚点自身能被认回多少
    print('  留一识别（锚点自己认自己）：')
    for p in PERSONS:
        ids = anchor_idx[p]
        if len(ids) < 2:
            continue
        s = np.zeros((len(ids), len(ids)), 'float32')
        for k, i in enumerate(ids):
            others = [j for j in ids if j != i]
            s[k] = (X[i] @ X[others].T).max(axis=1)
        # 混淆到谁
        wrong = Counter()
        for k, i in enumerate(ids):
            j = int(np.argmax(s[k]))
            bestp = PERSONS[[pp for pp in PERSONS if j in anchor_idx[pp]][0]]
            if bestp != p:
                wrong[bestp] += 1
        print('    %-4s %d/%d = %.0f%%   误判→ %s'
              % (p, len(ids) - sum(wrong.values()), len(ids),
                 100 * (len(ids) - sum(wrong.values())) / len(ids),
                 dict(wrong) or '无'))

    # 归类分布（以 0.5 为界）
    print('  0.50 阈值下的归类分布：')
    dist = Counter()
    for i in range(len(files)):
        if best[i] >= 0.50:
            dist[PERSONS[top1[i]]] += 1
    for p in PERSONS:
        print('    %-4s %4d 张' % (p, dist.get(p, 0)))
    unknown = int((best < 0.50).sum())
    print('    未知/未定 %4d 张 (%.1f%%)' % (unknown, 100 * unknown / len(files)))
    report[model] = {
        'cover_all': {str(th): float((best >= th).mean()) for th in
                      [0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70]},
        'dist_at_050': dict(dist),
        'unknown_at_050': unknown,
        'margin_median_anchor': float(np.median(margin[is_anchor])),
        'margin_median_other': float(np.median(margin[~is_anchor])),
    }

# ---------- 面板级：4274 个面板 ----------
pf = json.load(io.open('data/tmp/panel_emb_siglip.json', encoding='utf-8'))
P = np.load('data/tmp/panel_emb_siglip.npy')
print('\n=========== 面板级（%d 个面板）===========' % len(pf))
# 把面板按 chapter/page 归组，取每角色锚点所在页作为该角色的「代表页」
rep_pages = {}
for p in PERSONS:
    pgs = sorted(set(T['person'][p]['pages']))
    rep_pages[p] = set(pgs)
# 面板文件名形如 pages/v1/ch000-vol01_cover/p0001.jpg|p2#1
page_of = []
for f in pf:
    base = f.split('|')[0]
    pname = os.path.basename(base).split('.')[0]          # p0001
    ch = os.path.basename(os.path.dirname(base))           # ch001-〇〇序章
    try:
        page_of.append(int(pname[1:]))
    except Exception:
        page_of.append(-1)
page_of = np.array(page_of)
# 页面→章 的映射（从 heads_v4 文件名 page 号 + OCR 难对齐，这里用章内顺序近似）
print('  面板按页号分布：%d 页' % len(set(page_of[page_of > 0])))

# ---------- 名单级：OCR 词频 ----------
print('\n=========== 名单级（OCR 词频）===========')
names = None
for cand in ['data/tmp/ocr_words.json', 'data/tmp/name_locations.json']:
    if os.path.exists(cand):
        try:
            d = json.load(io.open(cand, encoding='utf-8'))
            print('  %s → %s' % (cand, type(d).__name__ +
                                 (' keys=%s' % list(d)[:6] if isinstance(d, dict)
                                  else ' len=%d' % len(d))))
            if isinstance(d, dict) and any(k in d for k in ('names', 'freq', 'words')):
                names = d
        except Exception as e:
            print('  %s 读取失败 %s' % (cand, e))
if names:
    print('  （名单明细见下方 JSON，脚本稍后单独汇总）')
else:
    print('  ⚠️ 未找到现成名词频表')

json.dump(report, io.open('data/tmp/coverage_5chars.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n写出 data/tmp/coverage_5chars.json')
