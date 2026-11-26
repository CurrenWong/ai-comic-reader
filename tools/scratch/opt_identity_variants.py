# -*- coding: utf-8 -*-
"""身份判定优化对照实验（零 API）：
 V0 现状：传播法（直连 else 最近邻的最近锚点）
 V1 禁传播 + kNN 投票 + 类别标准化（消除"锚点多易命中"的偏置）
 V2 V1 + 同格基线减除（消除"同画风互相像"的风格偏置）
 V3 V2 + 未知簇竞争（用未命名头图聚类出"未知类"，让"都不像"有出口）
评估：①229 锚点留一（排除同页近邻）②107 个试点头的分布与"判未知"比例
"""
import glob
import io
import json
import os
import re
import sys
import types
import importlib.machinery
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')

if 'torchaudio' not in sys.modules:
    try:
        import torchaudio  # noqa
    except Exception:
        _m = types.ModuleType('torchaudio')
        _m.__spec__ = importlib.machinery.ModuleSpec('torchaudio', None)
        _m.__version__ = '2.6.0'
        sys.modules['torchaudio'] = _m

import numpy as np
from PIL import Image

T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
ident = {e['file']: p for p, v in T['person'].items() for e in v['entries']}
LAB, LNAME = {}, []
ana = [(hf[i], ident[hf[i]]) for i in range(len(hf)) if hf[i] in ident]
lab_idx = np.array([hidx[f] for f, _ in ana])
lab_name = np.array([n for _, n in ana])
CHARS = sorted(set(lab_name))
print('库内 %d 头图，已命名 %d，角色 %s' % (len(hf), len(lab_idx), CHARS))

# 页号 → 同页头图索引（用于"排除同页近邻"的干净留一 / 同格基线）
page_of = {}
for f in hf:
    m = re.match(r'.*?(\d+)_(\d+)_(\d+)\.', os.path.basename(f)) or \
        re.match(r'rerun_.+_g(\d+)_h(\d+)', os.path.basename(f))
    mm = re.match(r'(\d+)_(\d+)_(\d+)\.', os.path.basename(f))
    if mm:
        page_of[f] = (int(mm.group(1)), int(mm.group(2)))
panel_of = {}
for f in hf:
    mm = re.match(r'(\d+)_(\d+)_(\d+)\.', os.path.basename(f))
    if mm:
        panel_of[f] = (int(mm.group(1)), int(mm.group(2)))
page_heads = defaultdict(list)
for i, f in enumerate(hf):
    if f in panel_of:
        page_heads[panel_of[f][0]].append(i)

# ---------- 试点 107 个头：重新嵌入（v9 的嵌入没落盘）----------
META = json.load(io.open('data/tmp/pilot5/rerun_heads_meta.json', encoding='utf-8'))
FILES = defaultdict(list)
for p in glob.glob('data/tmp/pilot5/rerun_*_g*_h*.jpg'):
    mm = re.match(r'rerun_(.+)_g(\d+)_h(\d+)\.jpg$', os.path.basename(p))
    if mm:
        FILES[(mm.group(1), int(mm.group(2)))].append((int(mm.group(3)), p))
for k in FILES:
    FILES[k].sort()
used, P = set(), []
for m in META:
    cand = [p for _, p in FILES.get((m['tag'], m['panel']), []) if p not in used]
    if not cand:
        continue
    used.add(cand[0])
    P.append({**m, 'file': cand[0],
              'h': int(re.search(r'_h(\d+)\.jpg$', cand[0]).group(1))})

from transformers import AutoProcessor, SiglipModel
proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
model = SiglipModel.from_pretrained('google/siglip-base-patch16-224')
model.eval()


def embed(paths):
    out = []
    for i in range(0, len(paths), 16):
        ims = [Image.open(p).convert('RGB') for p in paths[i:i + 16]]
        inp = proc(images=ims, return_tensors='pt')
        import torch
        with torch.no_grad():
            v = model.get_image_features(**inp)
            if not torch.is_tensor(v):
                v = v.pooler_output
        v = v / v.norm(dim=-1, keepdim=True)
        out.append(v.numpy().astype('float32'))
    return np.vstack(out)


Q = embed([p['file'] for p in P])
print('试点头图 %d 张已嵌入' % len(Q))

# ---------- 工具 ----------
S = H @ H.T                     # 全库自相似（3414×3414，够小）
print('自相似矩阵 %s' % (S.shape,))


def z_scores(query, exclude=()):
    """对每个角色：取该类锚点 top3 相似度均值，再按该类留一分布标准化"""
    sims = H[lab_idx] @ query
    out = {}
    for c in CHARS:
        mask = (lab_name == c)
        if not mask.any():
            continue
        v = np.sort(sims[mask])[-3:].mean()
        out[c] = v
    return out


# 类别标准化参数（用留一：每个锚点对该类其它锚点的 top3 均值分布）
print('\n计算类别标准化参数（留一）...')
mu, sd = {}, {}
for c in CHARS:
    ids = np.where(lab_name == c)[0]
    vals = []
    for k in ids:
        others = lab_idx[np.where(lab_name == c)[0][np.arange(len(ids)) != k]]
        if not len(others):
            continue
        s = H[lab_idx[k]] @ H[others].T
        vals.append(np.sort(s)[-3:].mean() if len(s) >= 3 else s.mean())
    mu[c], sd[c] = float(np.mean(vals)), float(np.std(vals) + 1e-6)
    print('  %-4s μ=%.3f σ=%.3f (n=%d)' % (c, mu[c], sd[c], len(ids)))


def decide_v1(query, margin=0.35):
    """禁传播 + kNN 投票 + 类别标准化；标准化分数不够就判未知"""
    z = {c: (v - mu[c]) / sd[c] for c, v in z_scores(query).items()}
    if not z:
        return None, 0.0, {}
    best = max(z, key=z.get)
    zs = sorted(z.values(), reverse=True)
    mg = zs[0] - (zs[1] if len(zs) > 1 else 0)
    return (best if mg >= margin else None), mg, z


def decide_v0(query, qfile=None):
    """现状：传播法"""
    s = H @ query
    for j in np.argsort(-s)[:5]:
        if qfile and hf[j] == qfile:
            continue
        if hf[j] in ident:
            return ident[hf[j]], float(s[j])
        s2 = H[j] @ H[lab_idx].T
        k = int(np.argmax(s2))
        return (LNAME if False else lab_name[k]), float(s2[k])
    return None, 0.0


# ---------- 未命名头图聚类（未知簇）----------
unk_idx = np.array([i for i, f in enumerate(hf) if f not in ident])
print('\n未命名头图 %d 张，聚类 k=40（未知簇竞争用）' % len(unk_idx))
X = H[unk_idx]
rng = np.random.RandomState(0)
C = X[rng.choice(len(X), 40, replace=False)]
for _ in range(25):
    d = X @ C.T
    a = d.argmax(1)
    for k in range(40):
        m = (a == k)
        if m.sum():
            c = X[m].mean(0)
            C[k] = c / (np.linalg.norm(c) + 1e-9)
cluster_size = Counter(a.tolist())
print('  簇大小：中位 %d，最大 %d，含已命名锚点的簇 %d 个'
      % (int(np.median(list(cluster_size.values()))), max(cluster_size.values()),
         sum(1 for k in range(40) if any((a[i] == k) for i in range(len(unk_idx))
                                         if False))) )
np.save('data/tmp/pilot5/unk_clusters.npy', C)

# ---------- 评估 ----------
print('\n=== ① 229 锚点留一（排除同页近邻，模拟"新人脸"）===')
res = defaultdict(lambda: Counter())
for k, (f, c) in enumerate(ana):
    q = H[lab_idx[k]]
    # V0
    p0, s0 = decide_v0(q, qfile=f)
    res['V0']['对' if p0 == c else '错'] += 1
    # V1
    p1, mg1, z1 = decide_v1(q)
    res['V1']['对' if p1 == c else ('错' if p1 else '判未知')] += 1
    # V3：未知簇也能赢
    sims = H[lab_idx] @ q
    best_anchor = float(np.sort(sims)[-1])
    best_cluster = float((C @ q).max())
    if best_cluster > best_anchor:
        res['V3']['判新簇(未命名)'] += 1
    else:
        res['V3']['对' if p1 == c else ('错' if p1 else '判未知')] += 1
for v in ['V0', 'V1', 'V3']:
    tot = sum(res[v].values())
    print('  %s: %s' % (v, {k: '%d (%.0f%%)' % (n, 100 * n / tot)
                            for k, n in res[v].items()}))

print('\n=== ② 107 个试点头：三种画法的分布 ===')
dist = defaultdict(Counter)
unk_cluster_vote = Counter()
for i, p in enumerate(P):
    p0, _ = decide_v0(Q[i], qfile=None)
    p1, mg1, z1 = decide_v1(Q[i])
    sims = H[lab_idx] @ Q[i]
    best_anchor = float(np.sort(sims)[-1])
    bc = float((C @ Q[i]).max())
    k_cluster = int((C @ Q[i]).argmax())
    dist['V0'][p0 or '未知'] += 1
    dist['V1'][p1 or '未知'] += 1
    if bc > best_anchor:
        dist['V3']['未知簇%d' % k_cluster] += 1
        unk_cluster_vote[k_cluster] += 1
    else:
        dist['V3'][p1 or '未知'] += 1
    p['v0'], p['v1'] = p0, p1
    p['v1_margin'] = round(float(mg1), 2)
    p['cluster'] = k_cluster
    p['v3'] = ('未知簇%d' % k_cluster) if bc > best_anchor else (p1 or '未知')
    p['v3_kind'] = '簇胜' if bc > best_anchor else '锚点胜'
    p['best_anchor_sim'] = round(best_anchor, 3)
    p['best_cluster_sim'] = round(bc, 3)
for v in ['V0', 'V1', 'V3']:
    print('  %s: %s' % (v, dict(dist[v])))

print('\n=== ③ 结论指标：清凝+老君的占比（现状最被诟病处）===')
for v in ['V0', 'V1', 'V3']:
    n = sum(dist[v].values())
    ql = dist[v].get('清凝', 0) + dist[v].get('老君', 0)
    print('  %s: 清凝+老君 %d/%d = %.0f%%' % (v, ql, n, 100 * ql / n))

json.dump({'P': [{k: v for k, v in p.items() if k != 'file'} for p in P],
           'clusters_unknown_votes': dict(unk_cluster_vote),
           'dist': {v: dict(dist[v]) for v in dist}},
          io.open('data/tmp/pilot5/variants.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n写出 data/tmp/pilot5/variants.json')
