# -*- coding: utf-8 -*-
"""在【同域验证集】（229 条已标注头，排除自身、并可排除同页）上做规则对照，
   目标：判对率尽量高、判进簇/判未知尽量低（用户诟病点）。
   R1 最近已命名锚点+阈值
   R2 top3均值 + 类内μ/共享σ 标准化（早期 100% 的那套）
   R3 全库最近邻（排除自身/同页）→ 已命名则直连；未命名则取它的最近命名锚点（传播）
   R4 R2 + 簇竞争（簇也用同一套标准化）
"""
import io
import json
import os
import re
from collections import Counter, defaultdict

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: p for p, v in T['person'].items() for e in v['entries']}
CL = np.load('data/tmp/pilot5/unk_clusters.npy')
CHARS = sorted(set(str(v) for v in ident.values()))
ana = [(f, str(ident[f]), hidx[f]) for f in hf if f in ident]
lab_idx = np.array([i for _, _, i in ana])
lab_name = np.array([n for _, n, _ in ana])
page_of, panel_of = {}, {}
for f in hf:
    m = re.match(r'(\d+)_(\d+)_(\d+)\.', os.path.basename(f))
    if m:
        page_of[f] = int(m.group(1))
        panel_of[f] = (int(m.group(1)), int(m.group(2)))

# 类内统计（留一：从各类自身排除该条）
mus, sig_pool = {}, []
for c in CHARS:
    pos = np.where(lab_name == c)[0]
    vs = []
    for k in pos:
        others = lab_idx[pos[pos != k]]
        if len(others) >= 3:
            s = H[lab_idx[k]] @ H[others].T
            vs.append(float(np.sort(s)[-3:].mean()))
    mus[c] = float(np.mean(vs))
    sig_pool += vs
SIG = float(np.std(sig_pool))
print('类内 top3 均值 μ：%s' % {c: round(mus[c], 3) for c in CHARS})
print('共享 σ=%.4f' % SIG)


def r1(q, f, hard):
    s = H @ q
    for j in np.argsort(-s):
        if hf[j] == f:
            continue
        if hard and page_of.get(hf[j]) == page_of.get(f):
            continue
        if hf[j] in ident:
            sim = float(s[j])
            return (ident[hf[j]], 'name') if sim >= 0.93 else (None, 'low')
        return None, 'first-unnamed'
    return None, 'none'


def r2(q, f, hard):
    s = H[lab_idx] @ q
    z = {}
    for c in CHARS:
        mask = (lab_name == c)
        v = float(np.sort(s[mask])[-3:].mean())
        z[c] = (v - mus[c]) / SIG
    # 排除自身所在类的一条会影响极小，忽略
    best = max(z, key=z.get)
    return (best, z[best]) if z[best] >= 0.30 else (None, z[best])


def r3(q, f, hard):
    s = H @ q
    for j in np.argsort(-s):
        if hf[j] == f:
            continue
        if hard and page_of.get(hf[j]) == page_of.get(f):
            continue
        nn = hf[j]
        if nn in ident:
            return ident[nn], float(s[j])
        s2 = H[j] @ H[lab_idx].T
        k = int(np.argmax(s2))
        return lab_name[k], float(s2[k])
    return None, 0.0


def r4(q, f, hard):
    """R2 + 簇竞争：簇侧用「该簇成员到簇心」的分布标准化"""
    s = H[lab_idx] @ q
    zc = {}
    for c in CHARS:
        mask = (lab_name == c)
        v = float(np.sort(s[mask])[-3:].mean())
        zc[c] = (v - mus[c]) / SIG
    best_c = max(zc, key=zc.get)
    # 簇：query 到各簇心
    cs = CL @ q
    # 簇的标准化：用「簇心与其成员的相似度」分布
    k = int(cs.argmax())
    # 近似：取该簇成员的平均自相似
    unk_idx = np.array([i for i in range(len(hf)) if hf[i] not in ident])
    mem = (CL @ H[unk_idx].T).argmax(0)
    sel = (CL[k] @ H[unk_idx[mem == k]].T) if (mem == k).any() else np.array([0.9])
    mu_k, sd_k = float(sel.mean()), float(sel.std() + 1e-6)
    z_k = (float(cs[k]) - mu_k) / sd_k
    if zc[best_c] >= 0.30:
        return best_c, zc[best_c]
    if z_k >= 0.5:
        return '未知簇%d' % k, z_k
    return None, z_k


for hard in [False, True]:
    print('\n=== %s ===' % ('排除同页所有头（更难）' if hard else '只排除自身'))
    for name, fn in [('R1 最近已命名锚点(≥0.93)', r1), ('R2 top3+类内标准化(≥0.30)', r2),
                     ('R3 全库最近邻+传播', r3), ('R4 R2+簇竞争', r4)]:
        acc = Counter()
        for f, c, i in ana:
            dec, info = fn(H[i], f, hard)
            acc['总'] += 1
            if dec == c:
                acc['判对'] += 1
            elif dec is None:
                acc['判未知'] += 1
            elif str(dec).startswith('未知簇'):
                acc['判进簇'] += 1
            elif dec in CHARS:
                acc['判成别的'] += 1
            else:
                acc['其他'] += 1
        n = acc['总']
        print('  %-26s 判对 %3d(%.0f%%) 判进簇 %3d(%.0f%%) 判未知 %3d(%.0f%%) 判成别的 %d'
              % (name, acc['判对'], 100 * acc['判对'] / n, acc['判进簇'],
                 100 * acc['判进簇'] / n, acc['判未知'], 100 * acc['判未知'] / n,
                 acc['判成别的']))
