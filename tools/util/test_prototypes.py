# -*- coding: utf-8 -*-
"""原型方案验证：每人挑一组代表性照片（k-medoids），用"最近原型"直接判未标注数据。

对比三条路：
A. 现聚类 + 簇标签传播（现在这版，继承聚类错误）
B. 全样本训练分类器（98.7%，但给不出"代表性照片"）
C. 原型最近邻（每个角色只有 k 张代表照，能直接给用户看，也能判未标注）
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
K = 12

e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
Xb = np.array([e[idx[k]] for k in heads])
Xe = np.load('data/tmp/emb_eva02_r224.npy')
ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
eidx = {k: i for i, k in enumerate(ef)}
Xe = np.array([Xe[eidx[k]] for k in heads])
norm = lambda X: X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
X = np.hstack([norm(Xb), norm(Xe)])

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = en['file'].replace('\\', '/')
        if k in idx:
            who[k] = p
lab_idx = [i for i, k in enumerate(heads) if k in who]
y = np.array([who[heads[i]] for i in lab_idx])
print('已确认 %d 张' % len(y))


def kmedoids(M, k):
    """贪心 k-medoids：先取最像类中心的，再每次补"离现有原型最远"的那张。"""
    c = M.mean(0)
    c = c / (np.linalg.norm(c) + 1e-9)
    S = [int(np.argmax(M @ c))]
    while len(S) < k:
        d = np.min(1 - M @ M[S].T, axis=1)
        d[S] = -1
        S.append(int(np.argmax(d)))
    return S


def protos_for(cls_idx, k=K):
    """从给定样本里选 k 个原型，返回全局下标列表。"""
    M = X[cls_idx]
    return [cls_idx[j] for j in kmedoids(M, min(k, len(cls_idx)))]


# ---------- 留一验证：原型方案 vs 全样本分类器 ----------
loo_pred = []
margins = []
for i in range(len(lab_idx)):
    gi = lab_idx[i]
    sims = {}
    for p in PEOPLE:
        pool = [lab_idx[j] for j in range(len(lab_idx))
                if y[j] == p and lab_idx[j] != gi]
        pr = protos_for(pool, K)
        sims[p] = float(np.max(X[gi] @ X[pr].T))
    order = sorted(sims, key=sims.get, reverse=True)
    loo_pred.append(order[0])
    margins.append(sims[order[0]] - sims[order[1]])
loo_pred = np.array(loo_pred)
margins = np.array(margins)
acc = float((loo_pred == y).mean())
per = {p: float((loo_pred[y == p] == p).mean()) for p in PEOPLE}
print('\n=== 原型最近邻（每人 %d 张代表照）留一 ===' % K)
print('  总准确率 %.1f%%   ' % (acc * 100)
      + '  '.join('%s %.0f%%' % (p, per[p] * 100) for p in PEOPLE))
print('  判对样本的 margin 中位 %.3f，判错 %.3f' %
      (np.median(margins[loo_pred == y]), np.median(margins[loo_pred != y])
       if (loo_pred != y).any() else -1))
# margin 阈值下的准确率/覆盖率
for thr in (0.02, 0.04, 0.06, 0.08, 0.12):
    m = margins >= thr
    if m.sum():
        print('   margin≥%.2f：覆盖 %d/%d（%.0f%%），其中准确 %.1f%%'
              % (thr, m.sum(), len(y), m.mean() * 100,
                 (loo_pred[m] == y[m]).mean() * 100))

# ---------- 全库用原型判定 ----------
P = {}
for p in PEOPLE:
    pool = [lab_idx[j] for j in range(len(lab_idx)) if y[j] == p]
    P[p] = protos_for(pool, K)
    print('%s 原型: %s' % (p, ', '.join(os.path.basename(heads[i]) for i in P[p])))

SIM = np.zeros((len(heads), 4))
for c, p in enumerate(PEOPLE):
    SIM[:, c] = np.max(X @ X[P[p]].T, axis=1)
order = np.argsort(-SIM, axis=1)
top1 = np.array([PEOPLE[i] for i in order[:, 0]])
top2 = np.array([PEOPLE[i] for i in order[:, 1]])
margin = SIM[np.arange(len(heads)), order[:, 0]] - SIM[np.arange(len(heads)), order[:, 1]]
print('\n=== 全库 3414 张的原型判定 ===')
for thr in (0.02, 0.04, 0.06, 0.08):
    ok = margin >= thr
    print('  margin≥%.2f：直给 %d 张（%.0f%%），其余 %d 张待人眼'
          % (thr, ok.sum(), ok.mean() * 100, (~ok).sum()))
print('  直给(margin≥0.04)的标签分布: %s'
      % dict(Counter(top1[margin >= 0.04])))
newchar = SIM.max(axis=1) < 0.45
print('  疑似新角色（与所有原型都不像，maxsim<0.45）：%d 张' % newchar.sum())

json.dump({'prototypes': {p: [os.path.basename(heads[i]) for i in P[p]]
                          for p in PEOPLE},
           'top1': {os.path.basename(heads[i]): [top1[i], top2[i], float(margin[i]),
                                                float(SIM[i].max())]
                    for i in range(len(heads))}},
          io.open('data/tmp/prototypes.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
np.save('data/tmp/proto_sim.npy', SIM)
print('\n-> data/tmp/prototypes.json')
