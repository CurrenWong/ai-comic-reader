# -*- coding: utf-8 -*-
"""白化口径的门限标定（修掉参考图不在缓存的崩溃；预计算负样本分布，避免重复算）。

① 门限：每个角色用「其余四人」的 z 分布 FPR=5% 分位
② 在该操作点上量：逐角色召回 / 被抢 / 误收他人
③ 已知难点复核（原始 top3 vs 白化集成）
④ 未标注头图：会判出多少（对比现行 1108 张）→ 你要确认的张数
"""
import io
import json
import os
from collections import defaultdict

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

miss = defaultdict(list)
for c in CH:
    for f in pos[c]:
        for m in MODELS:
            if f not in E[m][0]:
                miss[m].append(f)
if miss:
    print('⚠️ 不在嵌入缓存的锚点（已跳过）：%s'
          % {m: len(v) for m, v in miss.items()})
    for m, v in miss.items():
        print('    %s：%s' % (m, [os.path.basename(x) for x in v[:4]]))


def sc_model(m, qf, whitened=True, k=3):
    """该模型下，查询 qf 对五个类的 topk 分数（留一）。"""
    fx, H = E[m]
    if qf not in fx:
        return None
    Hx = W[m] if whitened else H
    out = {}
    for c in CH:
        idxs = [fx[f] for f in pos[c] if f in fx]
        if not idxs:
            continue
        V = Hx[idxs] @ Hx[fx[qf]]
        if fx[qf] in idxs:
            V = np.delete(V, idxs.index(fx[qf]))
        out[c] = float(np.sort(V)[-k:].mean()) if len(V) else -1.0
    return out


QS = [(f, c) for c in CH for f in pos[c] if all(f in E[m][0] for m in MODELS)]
print('参与标定的锚点 %d / %d' % (len(QS), sum(len(v) for v in pos.values())))

# 预计算：每个模型·每个类的负样本分布（其他四人对该类的分数）
raw = {f: {m: sc_model(m, f) for m in MODELS} for f, t in QS}
negstat = {}
for m in MODELS:
    for c in CH:
        vals = [raw[f][m][c] for f, t in QS if t != c and raw[f][m].get(c) is not None]
        negstat[(m, c)] = (float(np.mean(vals)), float(np.std(vals) + 1e-9))


def zvec(f):
    """三模型 z 平均 → {类: z}"""
    out = {}
    for c in CH:
        zs = []
        for m in MODELS:
            s = (raw.get(f) or {}).get(m)
            if not s or c not in s:
                continue
            mu, sd = negstat[(m, c)]
            zs.append((s[c] - mu) / sd)
        out[c] = float(np.mean(zs)) if zs else -1e9
    return out


Z = {f: zvec(f) for f, t in QS}
thr = {c: float(np.quantile([Z[f][c] for f, t in QS if t != c], 0.95)) for c in CH}
print('\n=== ① 门限（白化+集成 z 口径，FPR=5% 分位）===')
print('   %s' % {c: round(v, 2) for c, v in thr.items()})

per = {c: {'n': 0, 'tp': 0, 'miss': 0, 'stolen': 0, 'fp': 0} for c in CH}
for f, t in QS:
    z = Z[f]
    b = max(z, key=z.get)
    per[t]['n'] += 1
    if z[b] >= thr[b]:
        if b == t:
            per[t]['tp'] += 1
        else:
            per[t]['stolen'] += 1          # 自己人被别的角色抢走
            per[b]['fp'] += 1              # 别的角色误收
    else:
        per[t]['miss'] += 1                # 门限没过 → 判"未知"
print('\n=== ② 该操作点上的表现 ===')
print('   %-4s %-7s %-8s %-8s %-8s %s' % ('角色', '锚点', '认出(召回)', '没过门限',
                                          '被抢走', '误收他人'))
for c in CH:
    p = per[c]
    print('   %-4s %-7d %-8s %-8d %-8d %d'
          % (c, p['n'], '%d(%.0f%%)' % (p['tp'], 100 * p['tp'] / max(1, p['n'])),
             p['miss'], p['stolen'], p['fp']))
tot = sum(p['tp'] for p in per.values())
alln = sum(p['n'] for p in per.values())
print('   合计：认对 %d/%d = %.1f%%（其余走「未知」，不再硬塞）' % (tot, alln, 100 * tot / alln))

print('\n=== ③ 已知难点复核：原始 top3 vs 白化集成 ===')
for f, claim in [('chars/temp/heads_v4/0875_4_1.jpg', '清凝'),
                 ('chars/temp/heads_v4/0875_5_1.jpg', '玄离'),
                 ('chars/temp/heads_v4/0875_3_1.jpg', '玄离')]:
    if f not in E['siglipbasepatch16224'][0]:
        print('   %s 不在缓存，跳过' % os.path.basename(f))
        continue
    S1 = sc_model('siglipbasepatch16224', f, whitened=False, k=3)
    rk = sorted(S1, key=S1.get, reverse=True)
    z = zvec(f) if f in Z else zvec(f)
    zk = sorted(z, key=z.get, reverse=True)
    okr = rk[0] == claim
    okz = zk[0] == claim
    print('   %-14s（真值 %s）原始判「%s %.3f」%s ｜ 白化判「%s %+.2f」%s'
          % (os.path.basename(f), claim, rk[0], S1[rk[0]], '✓' if okr else '✗',
             zk[0], z[zk[0]], '✓' if okz else '✗'))

print('\n=== ④ 未标注头图：会判出多少 ===')
hd = E['siglipbasepatch16224'][0]
pos_all = {x for v in pos.values() for x in v}
unlab = [f for f in hd if f not in pos_all]
step = max(1, len(unlab) // 300)
sel = unlab[::step][:300]
cnt = defaultdict(int)
amb = 0
for f in sel:
    m0 = {m: sc_model(m, f, True, 3) for m in MODELS}
    if any(v is None for v in m0.values()):
        continue
    z = {}
    for c in CH:
        zs = [(m0[m][c] - negstat[(m, c)][0]) / negstat[(m, c)][1]
              for m in MODELS if c in m0[m]]
        z[c] = float(np.mean(zs)) if zs else -1e9
    b = max(z, key=z.get)
    if z[b] >= thr[b]:
        cnt[b] += 1
        if any(c != b and z[c] >= thr[c] for c in CH):
            amb += 1
print('   抽样 %d 张：判出 %d（%.1f%%）→ 外推全库 %d 张 ｜ 多角色争抢 %d 张'
      % (len(sel), sum(cnt.values()), 100 * sum(cnt.values()) / len(sel),
         int(sum(cnt.values()) / len(sel) * len(unlab)), amb))
print('   分项：%s' % dict(cnt))
print('   对照：现行原始 top3 τ=0.90 判出 1108 张（其中 1024 张挤在 0.90–0.935 脆弱带）')
json.dump({'thr': thr, 'per': per, 'tot': tot, 'n': alln,
           'sample': len(sel), 'claimed': sum(cnt.values()),
           'by_char': dict(cnt), 'ambiguous': amb,
           'extrapolated': int(sum(cnt.values()) / len(sel) * len(unlab))},
          io.open('data/tmp/calib_whiten.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/calib_whiten.json')
