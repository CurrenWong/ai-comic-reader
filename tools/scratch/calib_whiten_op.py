# -*- coding: utf-8 -*-
"""按白化分布标定门限（纯分析，不改管线默认）：
   ① 白化+三模型集成的分数 → 每个角色用"负样本 FPR=5%"定门限 → 在锚点上量召回/精度
   ② 已知难点复核：0875_4_1（你说=清凝）、0875_5_1（你说=玄离）在两种口径下的判定
   ③ 套到 3181 张未标注头图上：会判出多少（对比现行 1108 张）→ 直接影响你要确认的张数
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
    Wm = (Vt[:256] / (S[:256, None] / np.sqrt(len(Xc)) + 1e-9)).T
    Xw = Xc @ Wm
    W[m] = Xw / (np.linalg.norm(Xw, axis=1, keepdims=True) + 1e-9)

anchor = {c: [f for f in pos[c]] for c in CH}
QS = [(f, c) for c in CH for f in pos[c]]


def scores(model, qf, whitened=True):
    fx, H = E[model]
    Hx = W[model] if whitened else H
    out = {}
    for c in CH:
        idxs = [fx[f] for f in anchor[c] if f in fx]
        if not idxs:
            continue
        V = Hx[idxs] @ Hx[fx[qf]]
        if fx[qf] in idxs:
            V = np.delete(V, idxs.index(fx[qf]))
        out[c] = float(np.sort(V)[-3:].mean()) if len(V) else -1.0
    return out


def zscores(qf, whitened=True):
    """三模型各自按类内负样本分布标准化后平均。"""
    per = []
    for m in MODELS:
        sc = scores(m, qf, whitened)
        per.append(sc)
    out = {}
    for c in CH:
        vals = []
        for m, sc in zip(MODELS, per):
            neg = np.array([scores(m, f, whitened)[c] for f, t in QS if t != c])
            mu, sd = neg.mean(), neg.std() + 1e-9
            vals.append((sc[c] - mu) / sd)
        out[c] = float(np.mean(vals))
    return out


# ---------- ① 用「其余四人」的分数分布定门限 ----------
print('=== ① 标定（负样本 = 其余四人；门限取 FPR=5%% 分位）===')
neg_dist = {c: [] for c in CH}
anchor_scores = {}
for f, t in QS:
    z = zscores(f)
    anchor_scores[f] = (t, z)
    for c in CH:
        if c != t:
            neg_dist[c].append(z[c])
thr = {c: float(np.quantile(neg_dist[c], 0.95)) for c in CH}
print('   门限（白化集成 z 口径）：%s' % {c: round(v, 2) for c, v in thr.items()})
per = {c: {'tp': 0, 'fn': 0, 'fp': 0, 'n': 0} for c in CH}
for f, (t, z) in anchor_scores.items():
    b = max(z, key=z.get)
    per[t]['n'] += 1
    if z[b] >= thr[b]:                      # 过门限才算判出
        if b == t:
            per[t]['tp'] += 1
        else:
            per[t]['fn'] += 1
            per[b]['fp'] += 1
    else:
        per[t]['fn'] += 1
print('   %-4s %-8s %-8s %-8s %s' % ('角色', '锚点数', '召回', '被抢', '误收他人的数量'))
for c in CH:
    p = per[c]
    print('   %-4s %-8d %-8s %-8d %d'
          % (c, p['n'], '%.0f%%' % (100 * p['tp'] / max(1, p['n'])), p['fn'], p['fp']))
tot = sum(p['tp'] for p in per.values())
alln = sum(p['n'] for p in per.values())
print('   合计：判对 %d / %d = %.1f%% ｜ 其余走「未知」' % (tot, alln, 100 * tot / alln))

# ---------- ② 已知难点复核 ----------
print('\n=== ② 已知难点复核（原始 top3 vs 白化集成 z）===')
for f, claim in [('chars/temp/heads_v4/0875_4_1.jpg', '清凝'),
                 ('chars/temp/heads_v4/0875_5_1.jpg', '玄离'),
                 ('chars/temp/heads_v4/0875_3_1.jpg', '玄离')]:
    if f not in E['siglipbasepatch16224'][0]:
        print('   %s 不在嵌入缓存' % f)
        continue
    raw = {}
    for c in CH:                            # 原始口径（SigLIP top3 原始相似度）
        fx, H = E['siglipbasepatch16224']
        idxs = [fx[x] for x in anchor[c] if x in fx]
        V = H[idxs] @ H[fx[f]]
        if fx[f] in idxs:
            V = np.delete(V, idxs.index(fx[f]))
        raw[c] = float(np.sort(V)[-3:].mean())
    rk = sorted(raw, key=raw.get, reverse=True)
    z = zscores(f)
    zk = sorted(z, key=z.get, reverse=True)
    print('   %s（你指认=%s）' % (os.path.basename(f), claim))
    print('      原始 top3：%s' % ' ＞ '.join('%s %.3f' % (c, raw[c]) for c in rk[:4]))
    print('      白化集成：%s' % ' ＞ '.join('%s %+.2f' % (c, z[c]) for c in zk[:4]))
    print('      → 原始判「%s」%s ｜ 白化判「%s」%s'
          % (rk[0], '✓' if rk[0] == claim else '✗', zk[0], '✓' if zk[0] == claim else '✗'))

# ---------- ③ 套到未标注头图 ----------
print('\n=== ③ 未标注头图上会判出多少（影响你要确认的张数）===')
hd = E['siglipbasepatch16224'][0]
unlab = [f for f in hd if f not in {x for v in pos.values() for x in v}]
print('   未标注头图 %d 张' % len(unlab))
cnt = {c: 0 for c in CH}
amb = 0
step = max(1, len(unlab) // 12)
sel = unlab if len(unlab) <= 600 else unlab[::step][:600]
for f in sel:
    z = zscores(f)
    b = max(z, key=z.get)
    if z[b] >= thr[b]:
        cnt[b] += 1
        others = [c for c in CH if c != b and z[c] >= thr[c]]
        if others:
            amb += 1
sc = len(sel)
print('   抽样 %d 张：判出 %d（%.1f%%，外推全书约 %d 张）｜ 其中被多个角色同时认领 %d 张'
      % (sc, sum(cnt.values()), 100 * sum(cnt.values()) / sc,
         int(sum(cnt.values()) / sc * len(unlab)), amb))
print('   分项（抽样）：%s' % {c: cnt[c] for c in CH})
print('   对照：现行原始 top3 τ=0.90 在全库判出 1108 张')
json.dump({'thr': thr, 'per': per, 'unlabeled_sample': sc,
           'claimed': sum(cnt.values()), 'by_char': cnt,
           'extrapolated': int(sum(cnt.values()) / sc * len(unlab))},
          io.open('data/tmp/op_whiten.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/op_whiten.json')
