# -*- coding: utf-8 -*-
"""用用户确认的 9 张「未知角色」当负样本，量两件事：
   ① 现行规则（原始 top3 τ=0.90）对这 9 张的判定 = 直接量出误报
   ② 白化+集成（逐角色分位门限）对这 9 张的判定 = 新方法是否更稳
   ③ 六类基准：加入「未知角色」后，逐角色 AUC（正=该角色，负=其余四人+未知）
   ④ 未知检测能力：未知角色 vs 五人锚点的 AUC（能不能判"不是这五人"）
"""
import io
import json
import os

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
pos = {str(p): [e['file'] for e in v['entries']] for p, v in T['person'].items()}
FIVE = ['清凝', '老君', '无限', '玄离', '明王']
UNK = '未知角色'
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
THR = json.load(io.open('data/tmp/calib_whiten.json', encoding='utf-8'))['thr']
TAU_RAW = 0.90


def raw_scores(qf, k=3):
    """原始 SigLIP top3 相似度（对五个类）"""
    fx, H = E['siglipbasepatch16224']
    if qf not in fx:
        return None
    out = {}
    for c in FIVE:
        idxs = [fx[f] for f in pos[c] if f in fx]
        V = H[idxs] @ H[fx[qf]]
        if fx[qf] in idxs:
            V = np.delete(V, idxs.index(fx[qf]))
        out[c] = float(np.sort(V)[-k:].mean()) if len(V) else -1.0
    return out


def z_ens(qf, whitened=True, k=3):
    """三模型白化 z 平均（对五个类 + 未知角色）"""
    cls = FIVE + [UNK]
    out = {}
    for c in cls:
        zs = []
        for m in MODELS:
            fx, H = E[m]
            if qf not in fx:
                continue
            Hx = W[m] if whitened else H
            idxs = [fx[f] for f in pos[c] if f in fx]
            if not idxs:
                continue
            V = Hx[idxs] @ Hx[fx[qf]]
            if fx[qf] in idxs:
                V = np.delete(V, idxs.index(fx[qf]))
            top = float(np.sort(V)[-k:].mean()) if len(V) else -1.0
            # 负样本分布：其他类锚点
            negs = []
            for c2 in cls:
                if c2 == c:
                    continue
                for f2 in pos[c2]:
                    if f2 not in fx:
                        continue
                    i2 = [fx[f] for f in pos[c] if f in fx]
                    V2 = Hx[i2] @ Hx[fx[f2]]
                    negs.append(float(np.sort(V2)[-k:].mean()))
            mu, sd = np.mean(negs), np.std(negs) + 1e-9
            zs.append((top - mu) / sd)
        out[c] = float(np.mean(zs)) if zs else -1e9
    return out


print('=== ① 用户确认的 9 张「未知角色」，两种口径怎么判 ===')
print('   %-16s %-26s %s' % ('头图', '现行（原始 top3 τ=0.90）', '白化+集成（逐角色分位）'))
fp_raw = fp_wh = 0
rows = []
page_of = {e['file']: e.get('page') for v in T['person'].values() for e in v['entries']}
for f in pos[UNK]:
    r = raw_scores(f)
    z = z_ens(f)
    rb = max(r, key=r.get)
    zb = max(z, key=z.get)
    r_dec = ('%s %.3f %s' % (rb, r[rb], '→误报!' if r[rb] >= TAU_RAW else '→判未知')) \
        if r else '（无嵌入）'
    z_dec = '%s %+.2f %s' % (zb, z[zb], '→误报!' if z[zb] >= THR.get(zb, 9) else '→判未知')
    mis_r = bool(r) and r[rb] >= TAU_RAW
    mis_z = z[zb] >= THR.get(zb, 9)
    fp_raw += mis_r
    fp_wh += mis_z
    rows.append({'file': f, 'page': page_of.get(f), 'raw': r_dec, 'whiten': z_dec,
                 'raw_fp': mis_r, 'whiten_fp': mis_z})
    print('   %-16s %-26s %s' % (os.path.basename(f), r_dec, z_dec))
print('\n   误报：现行 %d/9 ｜ 白化+集成 %d/9' % (fp_raw, fp_wh))

print('\n=== ② 六类基准：逐角色 AUC（负样本 = 其余四人 + 未知角色）===')
fx, H = E['siglipbasepatch16224']
for name, wh in [('现行 原始 top3', False), ('白化+集成', True)]:
    line = []
    for c in FIVE:
        P, N = [], []
        for f in pos[c]:
            if f not in fx:
                continue
            for tgt in FIVE + [UNK]:
                idxs = [fx[x] for x in pos[tgt] if x in fx]
                if not idxs:
                    continue
                Hx = W['siglipbasepatch16224'] if wh else H
                V = Hx[idxs] @ Hx[fx[f]]
                if fx[f] in idxs:
                    V = np.delete(V, idxs.index(fx[f]))
                v = float(np.sort(V)[-3:].mean()) if len(V) else -1
                (P if tgt == c else N).append(v)
        a = np.array(P)
        b = np.array(N)
        r = np.argsort(np.concatenate([a, b])).argsort() + 1
        auc = (r[:len(a)].sum() - len(a) * (len(a) + 1) / 2) / (len(a) * len(b))
        line.append('%s %.3f' % (c, auc))
    print('   %-14s %s' % (name, ' ｜ '.join(line)))

print('\n=== ③ 未知检测：未知角色(9) vs 五个角色锚点 ===')
for name, wh in [('现行 原始 top3', False), ('白化+集成', True)]:
    Hx = W['siglipbasepatch16224'] if wh else H
    unk_sc, five_sc = [], []
    for f in pos[UNK]:
        if f not in fx:
            continue
        best = -9
        for c in FIVE:
            idxs = [fx[x] for x in pos[c] if x in fx]
            V = Hx[idxs] @ Hx[fx[f]]
            best = max(best, float(np.sort(V)[-3:].mean()))
        unk_sc.append(best)
    for c in FIVE:
        for f in pos[c]:
            if f not in fx:
                continue
            idxs = [fx[x] for x in pos[c] if x in fx]
            V = Hx[idxs] @ Hx[fx[f]]
            if fx[f] in idxs:
                V = np.delete(V, idxs.index(fx[f]))
            five_sc.append(float(np.sort(V)[-3:].mean()))
    a, b = np.array(five_sc), np.array(unk_sc)
    r = np.argsort(np.concatenate([a, b])).argsort() + 1
    auc = (r[:len(a)].sum() - len(a) * (len(a) + 1) / 2) / (len(a) * len(b))
    print('   %-14s AUC=%.3f（越高=越能把"未知角色"和五人分开）｜ 五人自身最低 %.3f '
          '｜ 未知角色最高 %.3f' % (name, auc, a.min(), b.max()))
json.dump({'unk_verdicts': rows, 'fp_raw': fp_raw, 'fp_whiten': fp_wh},
          io.open('data/tmp/unk_measure.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/unk_measure.json')
