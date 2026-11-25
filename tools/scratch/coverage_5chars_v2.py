# -*- coding: utf-8 -*-
"""五角色识别覆盖率 v2：数据驱动阈值 + margin + 页面级 + 名单级。"""
import io
import json
import os
import re
from collections import Counter, defaultdict

import numpy as np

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
print('锚点：' + ' '.join('%s=%d' % (p, len(anchor_idx[p])) for p in PERSONS)
      + ' 合计 %d / 头图 %d' % (int(is_anchor.sum()), len(files)))

EMB = {'siglip': np.load('data/tmp/emb_siglipbasepatch16224.npy'),
       'clip': np.load('data/tmp/emb_clipvitbasepatch32.npy'),
       'dino': np.load('data/tmp/emb_dinov2small.npy')}

# 头图文件名 → 页码：'chars/temp/heads_v4/0177_3_1.jpg' → 177
head_page = np.array([int(os.path.basename(f).split('_')[0]) for f in files])

out = {}
for model in ['siglip', 'clip', 'dino']:
    X = EMB[model]
    sims = np.stack([(X @ X[anchor_idx[p]].T).max(axis=1) for p in PERSONS], 1)
    o = np.argsort(-sims, 1)
    top1 = o[:, 0]
    best = sims[np.arange(len(files)), top1]
    second = sims[np.arange(len(files)), o[:, 1]]
    margin = best - second

    # ---- 留一：同角色相似度分布 → 用来定“同一人”的下限 ----
    loo_same = []
    for p in PERSONS:
        ids = anchor_idx[p]
        for i in ids:
            others = [j for j in ids if j != i]
            if others:
                loo_same.append(float((X[i] @ X[others].T).max()))
    loo_same = np.array(loo_same)
    # ---- 留一：跨角色相似度分布 → “不同人”的上限 ----
    loo_diff = []
    for p in PERSONS:
        for i in anchor_idx[p]:
            for q in PERSONS:
                if q == p:
                    continue
                loo_diff.append(float((X[i] @ X[anchor_idx[q]].T).max()))
    loo_diff = np.array(loo_diff)
    floor = float(np.percentile(loo_same, 10))     # 同角色下限
    ceil_ = float(np.percentile(loo_diff, 90))     # 跨角色上限

    print('\n================= %s =================' % model.upper())
    print('  同角色留一相似度：P5=%.3f 中位=%.3f P95=%.3f' %
          (np.percentile(loo_same, 5), np.median(loo_same), np.percentile(loo_same, 95)))
    print('  跨角色留一相似度：中位=%.3f P90=%.3f' % (np.median(loo_diff), ceil_))
    print('  → 判定门限：sim ≥ %.3f（且 margin ≥ 0.01）' % floor)
    print('  全体头图 best-sim 分布：P10=%.3f 中位=%.3f P90=%.3f' %
          (np.percentile(best, 10), np.median(best), np.percentile(best, 90)))
    print('  margin 分布：锚点中位=%.3f，非锚点中位=%.3f' %
          (np.median(margin[is_anchor]), np.median(margin[~is_anchor])))

    sel = (best >= floor) & (margin >= 0.01)
    unknown = ~sel
    dist = Counter()
    for i in np.where(sel)[0]:
        dist[PERSONS[top1[i]]] += 1
    print('  判定为已知角色：%d / %d = %.1f%%（未知 %d 张 = %.1f%%）'
          % (int(sel.sum()), len(files), 100 * sel.mean(),
             int(unknown.sum()), 100 * unknown.mean()))
    for p in PERSONS:
        n = dist.get(p, 0)
        print('     %-4s %4d 张，占库内 %.1f%%' % (p, n, 100 * n / len(files)))

    # 锚点自身召回（留一，用同角色其它锚点）
    rec = {}
    for p in PERSONS:
        ids = anchor_idx[p]
        ok = 0
        for i in ids:
            others = [j for j in ids if j != i]
            if not others:
                continue
            cand = {}
            for q in PERSONS:
                cand[q] = float((X[i] @ X[anchor_idx[q]].T).max())
            pred = max(cand, key=cand.get)
            ok += (pred == p)
        rec[p] = ok / max(1, len(ids))
        print('     %-4s 留一召回 %d/%d = %.0f%%' % (p, ok, len(ids), 100 * rec[p]))

    # 页面级：多少页至少有一个已知角色
    pg_sel = set(head_page[sel].tolist())
    pg_all = set(head_page.tolist())
    # 只统计真值表覆盖到的页范围
    print('  页面级：全书 %d 个有头图页，其中 %d 页（%.1f%%）至少出现一个这五人'
          % (len(pg_all), len(pg_sel), 100 * len(pg_sel) / len(pg_all)))

    out[model] = {'floor': floor, 'ceil_diff': ceil_[:0] if False else ceil_,
                  'cover': float(sel.mean()), 'unknown': int(unknown.sum()),
                  'dist': dict(dist), 'loo_recall': rec,
                  'pages_with_known': len(pg_sel), 'pages_total': len(pg_all),
                  'best_pct': [float(np.percentile(best, q)) for q in (10, 50, 90)]}

# ---------------- 名单级：OCR 名词频 ----------------
print('\n================= 名单级（OCR 词频）=================')
words = None
p_ = 'data/tmp/ocr_words.json'
if os.path.exists(p_):
    d = json.load(io.open(p_, encoding='utf-8'))
    print('ocr_words.json 结构：%s' % (list(d)[:8] if isinstance(d, dict) else 'list len=%d' % len(d)))
    if isinstance(d, dict):
        for k, v in list(d.items())[:3]:
            print('   %s → %s' % (k, str(v)[:200]))
    words = d

# 尝试现场统计（jieba）
name_counts = None
try:
    import jieba.posseg as pseg
    jieba.setLogLevel(60)
    cnt = Counter()
    for line in io.open('data/ocr.jsonl', encoding='utf-8'):
        rec = json.loads(line)
        for ln in rec.get('lines', []):
            for w, flag in pseg.cut(ln):
                w = w.strip()
                if len(w) < 2:
                    continue
                if flag in ('nr', 'nz', 'nrt', 'nrfg'):
                    cnt[w] += 1
    name_counts = cnt
    print('jieba 词性抽取：候选名 %d 个' % len(cnt))
except Exception as e:
    print('jieba 不可用（%s）' % e)

if name_counts:
    top = name_counts.most_common(40)
    print('  词频前 40：')
    for w, c in top:
        mark = ' ★已知角色' if w in PERSONS or w in ('狗哥', '小清凝') else ''
        print('    %-8s %4d%s' % (w, c, mark))
    ours = sum(c for w, c in name_counts.items()
               if w in PERSONS or w in ('狗哥', '小清凝'))
    named_total = sum(c for c in name_counts.values() if c >= 2)
    distinct = sum(1 for c in name_counts.values() if c >= 2)
    print('  五个角色名字出现次数：%d（狗哥/小清凝计入）' % ours)
    print('  全部具名候选（≥2 次）：%d 个，%d 次' % (distinct, named_total))
    print('  → 名字覆盖：%.1f%% 的具名提及' % (100 * ours / max(1, named_total)))
    out['ocr'] = {'ours_mentions': ours, 'named_total_mentions': named_total,
                  'distinct_named': distinct, 'top40': top}

json.dump(out, io.open('data/tmp/coverage_5chars.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n写出 data/tmp/coverage_5chars.json')
