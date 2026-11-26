# -*- coding: utf-8 -*-
"""真值表内部交叉反例基准：评某角色时，其余四人锚点即负样本。

正样本 = 该角色锚点（留一）｜ 负样本 = 其余四人锚点对该评分函数的得分
指标：AUC（阈值无关分离度）、五选一准确率、FPR=5% 召回、重叠带

方法：
  M1 最近锚点          top1
  M2 top3 均值（现行）
  M3 top10 均值
  M4 z_neg            用该类负样本分布标准化（抵消类间基准差）
  M5 白化 + top3      头图库上 PCA 白化（256 维）后再算
  M6 三模型集成        SigLIP/CLIP/DINOv2 各自 z_neg 后逐图平均
  M7 白化 + 三模型集成
"""
import io
import json
import os

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
pos = {str(p): [e['file'] for e in v['entries']] for p, v in T['person'].items()}
CH = sorted(pos)
MODELS = ['siglipbasepatch16224', 'clipvitbasepatch32', 'dinov2small']
E, W = {}, {}
for m in MODELS:
    fs = json.load(io.open('data/tmp/emb_%s.json' % m, encoding='utf-8'))
    H = np.load('data/tmp/emb_%s.npy' % m).astype('float32')
    H = H / (np.linalg.norm(H, axis=1, keepdims=True) + 1e-9)
    E[m] = ({f: i for i, f in enumerate(fs)}, H)
    mu = H.mean(0, keepdims=True)
    Xc = H - mu
    U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
    k = 256
    Wm = (Vt[:k] / (S[:k, None] / np.sqrt(len(Xc)) + 1e-9)).T
    Xw = Xc @ Wm
    W[m] = Xw / (np.linalg.norm(Xw, axis=1, keepdims=True) + 1e-9)
    print('%-22s %d 条 ｜ 白化 768→%d（方差 %.1f%%）' % (m, len(fs), k,
      100 * (S[:k] ** 2).sum() / (S ** 2).sum()))

QUERIES = [(f, c) for c in CH for f in pos[c]]
print('锚点：%s（共 %d）' % ({c: len(pos[c]) for c in CH}, len(QUERIES)))


def score_map(model, whitened=False, k=3):
    """{类: {文件: topk 均值}}；查询属该类时留一剔除自身。"""
    fx, H = E[model]
    Hx = W[model] if whitened else H
    out = {c: {} for c in CH}
    for c in CH:
        idxs = [fx[f] for f in pos[c] if f in fx]
        if not idxs:
            continue
        A = Hx[idxs]
        for f, t in QUERIES:
            if f not in fx:
                continue
            V = A @ Hx[fx[f]]
            if t == c and fx[f] in idxs:
                V = np.delete(V, idxs.index(fx[f]))
            out[c][f] = float(np.sort(V)[-k:].mean()) if len(V) else -1.0
    return out


def to_posneg(sm):
    r = {c: {'pos': [], 'neg': []} for c in CH}
    for c in CH:
        for f, t in QUERIES:
            v = sm[c].get(f)
            if v is None:
                continue
            r[c]['pos' if t == c else 'neg'].append(v)
    return r


def zify(r):
    """按该类负样本分布标准化。"""
    z = {}
    for c in CH:
        n = np.array(r[c]['neg'], dtype=float)
        mu, sd = (n.mean(), n.std() + 1e-9) if len(n) else (0.0, 1.0)
        z[c] = {'pos': list((np.array(r[c]['pos'], dtype=float) - mu) / sd),
                'neg': list((n - mu) / sd)}
    return z


def auc(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if len(a) == 0 or len(b) == 0:
        return float('nan')
    r = np.argsort(np.concatenate([a, b])).argsort() + 1
    return float((r[:len(a)].sum() - len(a) * (len(a) + 1) / 2) / (len(a) * len(b)))


def recall5(a, b, fpr=0.05):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if len(a) == 0 or len(b) == 0:
        return float('nan'), float('nan')
    thr = float(np.quantile(b, 1 - fpr))
    return float(np.mean(a >= thr)), thr


def acc5(sm):
    """五选一：argmax（留一后的分数已经不含自身）。"""
    ok = n = 0
    for f, t in QUERIES:
        vals = {c: sm[c][f] for c in CH if f in sm[c]}
        if not vals:
            continue
        n += 1
        if max(vals, key=vals.get) == t:
            ok += 1
    return (ok / n if n else float('nan')), n


S1 = score_map('siglipbasepatch16224', False, 1)
S2 = score_map('siglipbasepatch16224', False, 3)
S3 = score_map('siglipbasepatch16224', False, 10)
S5 = score_map('siglipbasepatch16224', True, 3)
Z2 = zify(to_posneg(S2))
RAW = {'M1 最近锚点': to_posneg(S1), 'M2 top3（现行）': to_posneg(S2),
       'M3 top10': to_posneg(S3), 'M5 白化+top3': to_posneg(S5), 'M4 z_neg': Z2}

# M6 / M7：三模型各自 z 后平均
for tag, wh in [('M6 三模型集成', False), ('M7 白化+三模型集成', True)]:
    per = {}
    for m in MODELS:
        sm = W and score_map(m, wh, 3)
        per[m] = zify(to_posneg(sm))
    comb = {c: {'pos': [], 'neg': []} for c in CH}
    for c in CH:
        for cls in ('pos', 'neg'):
            for arr in zip(*[per[m][c][cls] for m in MODELS]):
                comb[c][cls].append(float(np.mean(arr)))
    RAW[tag] = comb

print('\n=== 类间分离度（正样本=该角色，负样本=其余四人）===')
summary = {}
for name, r in RAW.items():
    print('\n%s' % name)
    print('   %-4s %-6s %-9s %-9s %-7s %-9s %s'
          % ('角色', 'AUC', '正-中位', '负-中位', '重叠带', 'FPR5%召回', '正-p5/p95 vs 负-p95'))
    summary[name] = {}
    for c in CH:
        p, n = r[c]['pos'], r[c]['neg']
        rec, thr = recall5(p, n)
        ov = float(np.mean(np.array(n) >= np.quantile(p, 0.05))) if len(p) else float('nan')
        summary[name][c] = {'auc': auc(p, n), 'pos_med': float(np.median(p)),
                            'neg_med': float(np.median(n)), 'overlap': ov, 'rec5': rec,
                            'pos_p5': float(np.quantile(p, 0.05)),
                            'pos_p95': float(np.quantile(p, 0.95)),
                            'neg_p95': float(np.quantile(n, 0.95)), 'thr5': thr,
                            'n_pos': len(p), 'n_neg': len(n)}
        print('   %-4s %.3f  %+.3f   %+.3f   %.2f    %.2f      %.3f/%.3f vs %.3f'
              % (c, summary[name][c]['auc'], summary[name][c]['pos_med'],
                 summary[name][c]['neg_med'], ov, rec,
                 summary[name][c]['pos_p5'], summary[name][c]['pos_p95'],
                 summary[name][c]['neg_p95']))
    ap = [x for c in CH for x in r[c]['pos']]
    an = [x for c in CH for x in r[c]['neg']]
    summary[name]['_宏平均'] = {'auc': auc(ap, an)}

print('\n=== 五选一准确率（留一 argmax）===')
acc = {}
for name, sm in [('M1 最近锚点', S1), ('M2 top3（现行）', S2), ('M3 top10', S3),
                 ('M5 白化+top3', S5)]:
    a, n = acc5(sm)
    acc[name] = a
    print('   %-16s %.1f%%（%d 条）' % (name, 100 * a, n))
print('\n=== 宏平均 AUC 排名 ===')
for name in sorted(summary, key=lambda x: -(summary[x]['_宏平均']['auc']
                                            if '_宏平均' in summary[x] else 0)):
    print('   %-20s %.3f' % (name, summary[name]['_宏平均']['auc']))
json.dump({'summary': {k: {c: v for c, v in d.items()} for k, d in summary.items()},
           'acc5': acc,
           'dist': {k: {c: {'pos': [round(x, 4) for x in RAW[k][c]['pos']],
                            'neg': [round(x, 4) for x in RAW[k][c]['neg']]} for c in CH}
                    for k in RAW}},
          io.open('data/tmp/bench_cross.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/bench_cross.json')
