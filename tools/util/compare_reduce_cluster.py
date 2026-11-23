# -*- coding: utf-8 -*-
"""先降维再聚类：PCA / 去掉前 N 主成分 / 白化，再用层次聚类与 HDBSCAN 评 BCubed。

基线：原始 768 维，层次 t=0.10 → F1 0.681（跨人簇 0）；t=0.14 → F1 0.751（跨人簇 3）
产物：chars/头图聚类/降维后聚类对比.md、data/clusters/reduce_cmp.json
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']

e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
files = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = en['file'].replace('\\', '/')
        if k in idx:
            who[k] = p

# 与生产管线一致：把最初 44 个锚点也拼进聚类输入（保证基线可比）
ORIG_SRC = ('确认图(679ac59种子)', '用户点名(heads_v4)')
anchors = [en['file'].replace('\\', '/') for p in PEOPLE
           for en in final['person'][p]['entries'] if en['source'] in ORIG_SRC]
all_files = files + anchors
N = len(files)
X = np.array([e[idx[k]] for k in all_files])
X = X / np.linalg.norm(X, axis=1, keepdims=True)
print('聚类输入 %d（头图 %d + 锚点 %d）' % (len(all_files), N, len(anchors)))

lab_idx = [i for i, k in enumerate(files) if k in who]
person = [who[files[i]] for i in lab_idx]
per_count = Counter(person)
print('已确认样本 %d：%s' % (len(lab_idx), dict(per_count)))


def normalize(A):
    return A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-12)


def bcubed(labels):
    cl = defaultdict(list)
    for pos, gi in enumerate(lab_idx):
        c = labels[gi]
        cl[('noise', pos) if c == -1 else c].append(pos)
    Ps, Rs = [], []
    for pos in range(len(lab_idx)):
        c = labels[lab_idx[pos]]
        members = cl[('noise', pos)] if c == -1 else cl[c]
        same = sum(1 for q in members if person[q] == person[pos])
        Ps.append(same / len(members))
        Rs.append(same / per_count[person[pos]])
    P, R = float(np.mean(Ps)), float(np.mean(Rs))
    return P, R, (0 if P + R == 0 else 2 * P * R / (P + R))


def mixed(labels):
    return sum(1 for c in set(labels) if c != -1 and len(
        {person[pos] for pos, gi in enumerate(lab_idx) if labels[gi] == c}) > 1)


# ---------- 降维变换 ----------
from sklearn.decomposition import PCA

Xs = {'原始 768 维': X}


def add_pca(name, A, k, whiten=False, drop=0):
    B = A
    if drop:
        p = PCA(n_components=drop, random_state=0).fit(A)
        B = A - (A @ p.components_.T) @ p.components_    # 扣掉前 drop 个主成分
    p = PCA(n_components=k, whiten=whiten, random_state=0).fit(B)
    return normalize(p.transform(B))


for k in (256, 128, 64, 32):
    Xs['PCA-%d' % k] = add_pca('PCA-%d' % k, X, k)
for d in (1, 2, 4, 8):
    Xs['扣前%d主成分+PCA-128' % d] = add_pca('x', X, 128, drop=d)
Xs['PCA-128 白化'] = add_pca('w', X, 128, whiten=True)

# 非线性：RBF 核 PCA；对照：高斯随机投影
from sklearn.decomposition import KernelPCA
from sklearn.random_projection import GaussianRandomProjection

kp = KernelPCA(n_components=128, kernel='rbf', gamma=1.0 / X.shape[1],
               random_state=0, n_jobs=-1)
Xs['RBF核PCA-128'] = normalize(kp.fit_transform(X))
Xs['高斯随机投影-128'] = normalize(
    GaussianRandomProjection(n_components=128, random_state=0).fit_transform(X))
print('变换完成：%s' % list(Xs))

# 解释方差：看前几个主成分占多少（"共同风格"有多强）
pv = PCA(n_components=32, random_state=0).fit(X).explained_variance_ratio_
print('\n前 8 主成分解释方差：%s' % np.round(pv[:8] * 100, 2))
print('前 32 主成分累计 %.1f%%' % (pv.sum() * 100))

from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist
import hdbscan

TS = [0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20]
TARGET_K = [2500, 1458, 949, 583, 349, 217, 136]     # 按簇数对齐比较
results = []


def fcluster_k(Zl, n, K):
    """取阈值使簇数恰为 K（按合并距离切）。"""
    i = n - K                       # 切在第 i 个合并之前
    if i <= 0:
        return None
    t = Zl[i - 1, 2]
    lab = fcluster(Zl, t=t, criterion='distance')
    tries = 0
    while len(set(lab)) != K and tries < 40:
        t = t * (1 + 1e-6) if len(set(lab)) > K else t * (1 - 1e-6)
        lab = fcluster(Zl, t=t, criterion='distance')
        tries += 1
    return lab if len(set(lab)) == K else None


def evaluate(name, A):
    Zl = linkage(pdist(A, metric='cosine'), method='average')
    n = len(A)
    best0 = None
    for K in TARGET_K:
        lab = fcluster_k(Zl, n, K)
        if lab is None:
            continue
        P, R, F = bcubed(lab)
        m = mixed(lab)
        results.append({'transform': name, 'K_target': K, 'K': len(set(lab)),
                        'P': float(P), 'R': float(R), 'F1': float(F), 'mixed': m})
        print('%-22s K=%-5d P=%.3f R=%.3f F1=%.3f 跨人簇 %d'
              % (name, len(set(lab)), P, R, F, m))
        if m == 0 and (best0 is None or F > best0['F1']):
            best0 = {'K': len(set(lab)), 'F1': F, 'P': P, 'R': R}
    if best0:
        print('%-22s ★ 零跨人簇最佳 K=%d F1=%.3f（P=%.3f R=%.3f）'
              % (name, best0['K'], best0['F1'], best0['P'], best0['R']))
    # 平滑阈值扫描（保留原口径，做对照）
    for t in TS:
        lab = fcluster(Zl, t=t, criterion='distance')
        P, R, F = bcubed(lab)
        results.append({'transform': name, 'K_target': None, 't': t,
                        'K': len(set(lab)), 'P': float(P), 'R': float(R),
                        'F1': float(F), 'mixed': mixed(lab)})
    # HDBSCAN 上也试三组
    Dm = np.clip(1.0 - (A @ A.T), 0, 2).astype('float64')
    np.fill_diagonal(Dm, 0.0)
    for mcs, ms in [(5, 3), (15, 3), (40, 3)]:
        cl = hdbscan.HDBSCAN(min_cluster_size=mcs, min_samples=ms,
                             metric='precomputed').fit_predict(Dm)
        lab = cl[:N]
        P, R, F = bcubed(lab)
        results.append({'transform': name, 'method': 'HDBSCAN mcs=%d' % mcs,
                        'K': len(set(lab) - {-1}), 'K_target': None,
                        'P': float(P), 'R': float(R), 'F1': float(F),
                        'mixed': mixed(lab)})
        print('%-22s HDBSCAN mcs=%-2d 簇%4d P=%.3f R=%.3f F1=%.3f 跨人簇 %d'
              % (name, mcs, len(set(lab) - {-1}), P, R, F, mixed(lab)))


for name, A in Xs.items():
    evaluate(name, A)

print('\n=== 全部结果按 F1 排序前 12 ===')
for r in sorted(results, key=lambda r: -r['F1'])[:12]:
    tag = r.get('method') or ('层次 t=%.2f' % r['t'] if r.get('t') else '层次 K=%s' % r.get('K_target'))
    print('  %-22s %-16s 簇%5d P=%.3f R=%.3f F1=%.3f 跨人簇 %d'
          % (r['transform'], tag, r['K'], r['P'], r['R'], r['F1'], r['mixed']))

print('\n=== 各变换「零跨人簇」下的最佳 F1（这才是可用的）===')
for name in Xs:
    z = [r for r in results if r['transform'] == name and r['mixed'] == 0]
    if not z:
        print('  %-22s 无零跨人簇配置' % name)
        continue
    b = max(z, key=lambda r: r['F1'])
    print('  %-22s K=%-5d P=%.3f R=%.3f F1=%.3f'
          % (name, b['K'], b['P'], b['R'], b['F1']))

print('\n=== 按簇数对齐的完整表（列=目标 K，值=F1 / 跨人簇）===')
hdr = '%-22s' % '变换'
for K in TARGET_K:
    hdr += ' %13s' % ('K=%d' % K)
print(hdr)
for name in Xs:
    line = '%-22s' % name
    for K in TARGET_K:
        r = next((x for x in results if x['transform'] == name
                  and x['K_target'] == K), None)
        line += ' %13s' % ('%.3f/%d' % (r['F1'], r['mixed']) if r else '—')
    print(line)

json.dump({'results': results, 'pca_var': [float(v) for v in pv]},
          io.open('data/clusters/reduce_cmp.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

L = ['# 先降维再聚类：对比结果\n',
     '基线：原始 768 维 SigLIP + 44 锚点，层次平均连接：'
     't=0.10（相似度 0.90）→ 1458 簇，P=1.000 / R=0.537 / **F1 0.698**，跨人簇 0。\n',
     '评分 = BCubed（159 个已确认样本）。\n',
     '\n## PCA 解释方差（"共同风格"有多强）\n',
     '\n前 8 个主成分：%s（%%）；前 32 个累计 **%.1f%%**\n'
     % ('、'.join('%.2f' % (v * 100) for v in pv[:8]), pv.sum() * 100),
     '\n> 第一个主成分单独占 15.7% —— 这就是"所有头图都很像"的那个方向。\n',
     '\n## 按「簇数对齐」比较（同粒度才有可比性）\n',
     '\n表格每个单元为 `F1 / 跨人簇数`：\n',
     '\n| 变换 | ' + ' | '.join('K=%d' % K for K in TARGET_K) + ' |',
     '|---|' + '---|' * len(TARGET_K)]
for name in Xs:
    cells = []
    for K in TARGET_K:
        r = next((x for x in results if x['transform'] == name
                  and x['K_target'] == K), None)
        cells.append('%.3f / %d' % (r['F1'], r['mixed']) if r else '—')
    L.append('| %s | %s |' % (name, ' | '.join(cells)))
L.append('\n## 各变换「零跨人簇」下的最佳 F1\n')
L.append('\n| 变换 | K | P | R | F1 |')
L.append('|---|---|---|---|---|')
for name in Xs:
    z = [r for r in results if r['transform'] == name and r['mixed'] == 0]
    if not z:
        L.append('| %s | — | — | — | 无零跨人簇配置 |' % name)
        continue
    b = max(z, key=lambda r: r['F1'])
    L.append('| %s | %d | %.3f | %.3f | **%.3f** |'
             % (name, b['K'], b['P'], b['R'], b['F1']))
L.append('\n## HDBSCAN 在各变换上\n')
L.append('\n| 变换 | mcs | 簇数 | P | R | F1 | 跨人簇 |')
L.append('|---|---|---|---|---|---|---|')
for r in [x for x in results if str(x.get('method', '')).startswith('HDBSCAN')]:
    L.append('| %s | %s | %d | %.3f | %.3f | %.3f | %d |'
             % (r['transform'], r['method'].split('=')[-1], r['K'], r['P'], r['R'],
                r['F1'], r['mixed']))
io.open('chars/头图聚类/降维后聚类对比.md', 'w', encoding='utf-8').write('\n'.join(L))
print('\n-> chars/头图聚类/降维后聚类对比.md')
