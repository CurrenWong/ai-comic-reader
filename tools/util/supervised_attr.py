# -*- coding: utf-8 -*-
"""有监督降维/分类能否改善"人头归属"？（留一验证）

实验 A：逐张归属（159 个已确认样本，留一）
  基线 = 原始 768 维最近类中心；对比 LDA(3维)、逻辑回归、kNN
实验 B：逐簇归属（留一簇：把被测簇从训练集剔除后再判整簇）
  这是用户真正的任务：给未知簇定归属
产物：chars/头图聚类/有监督归属实验.md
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
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        k = en['file'].replace('\\', '/')
        if k in idx:
            who[k] = p
lab_files = [k for k in heads if k in who]
X = np.array([e[idx[k]] for k in lab_files])
X = X / np.linalg.norm(X, axis=1, keepdims=True)
y = np.array([who[k] for k in lab_files])
print('已确认样本 %d：%s' % (len(y), dict(Counter(y))))

from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut, cross_val_predict
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

print('\n=== 实验 A：逐张归属（留一）===')
res = {}


def score(name, pred):
    acc = float((pred == y).mean())
    per = {p: float((pred[y == p] == p).mean()) for p in PEOPLE if (y == p).any()}
    res[name] = {'acc': acc, 'per': per}
    print('  %-22s 总 %.1f%%   %s' % (name, acc * 100,
                                      '  '.join('%s %.0f%%' % (p, per[p] * 100)
                                                for p in per)))
    return acc


loo = LeaveOneOut()
# 基线：最近类中心（留一）
pred_c = []
for tr, te in loo.split(X):
    cent = {p: X[tr][y[tr] == p].mean(axis=0) for p in PEOPLE if (y[tr] == p).any()}
    cent = {p: v / np.linalg.norm(v) for p, v in cent.items()}
    s = {p: float(X[te[0]] @ v) for p, v in cent.items()}
    pred_c.append(max(s, key=s.get))
score('原始768维·最近类中心', np.array(pred_c))

score('原始768维·kNN(k=5)', cross_val_predict(
    KNeighborsClassifier(n_neighbors=5, metric='cosine'), X, y, cv=loo))
score('原始768维·逻辑回归', cross_val_predict(
    make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=1.0)),
    X, y, cv=loo))
score('LDA(3维)', cross_val_predict(
    LinearDiscriminantAnalysis(n_components=3), X, y, cv=loo))
score('LDA(3维)+kNN(5)', cross_val_predict(
    make_pipeline(LinearDiscriminantAnalysis(n_components=3),
                  KNeighborsClassifier(n_neighbors=5)), X, y, cv=loo))
score('逻辑回归·L2强正则', cross_val_predict(
    make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=0.05)),
    X, y, cv=loo))

# ---------- 实验 B：逐簇归属（留一簇）----------
print('\n=== 实验 B：逐簇归属（把被测簇整个从训练集剔除）===')
unk = json.load(io.open('data/clusters/unknown_clusters.json', encoding='utf-8'))
mem = {c['cluster']: sorted(c['files']) for c in unk}
CONF = {1294: '清凝', 1346: '老君', 1153: '玄离', 1108: '老君'}


def predict_cluster(cl_files, model='centroid'):
    tr_mask = np.array([k not in set(cl_files) for k in lab_files])
    Xtr, ytr = X[tr_mask], y[tr_mask]
    Xte = np.array([e[idx[k]] for k in cl_files if k in idx])
    Xte = Xte / np.linalg.norm(Xte, axis=1, keepdims=True)
    pers = [p for p in PEOPLE if (ytr == p).any()]
    if model == 'centroid':
        cent = {p: Xtr[ytr == p].mean(axis=0) for p in pers}
        cent = {p: v / np.linalg.norm(v) for p, v in cent.items()}
        S = np.array([[float(x @ cent[p]) for p in pers] for x in Xte])
    else:
        clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=0.05))
        clf.fit(Xtr, ytr)
        cols = [list(clf.classes_).index(p) for p in pers]
        S = clf.predict_proba(Xte)[:, cols]
    vote = Counter()
    for row in S:
        vote[pers[int(np.argmax(row))]] += 1
    majority = vote.most_common(1)[0]
    marg = float((np.sort(S, axis=1)[:, -1] - np.sort(S, axis=1)[:, -2]).mean())
    return majority[0], majority[1] / len(S), marg, dict(vote)


for model in ('centroid', 'logreg'):
    ok = 0
    print('  --- 模型：%s ---' % model)
    for cid, truth in CONF.items():
        fs = mem[cid]
        pred, share, marg, vote = predict_cluster(fs, model)
        tag = '✓' if pred == truth else '✗'
        ok += pred == truth
        print('    簇%-5d 真=%-4s → 判=%-4s %s  占%.0f%%  边界间隔%.3f  %s'
              % (cid, truth, pred, tag, share * 100, marg, vote))
    print('    → %d/%d 正确' % (ok, len(CONF)))
    res['cluster_%s' % model] = {'correct': ok, 'total': len(CONF)}

# ---------- 应用到未确认簇 ----------
print('\n=== 应用：未确认大簇的监督归属（logreg）===')
rows = []
for c in sorted(unk, key=lambda c: -c['n']):
    cid = c['cluster']
    if cid in CONF:
        continue
    pred, share, marg, vote = predict_cluster(mem[cid], 'logreg')
    rows.append((cid, len(mem[cid]), pred, share, marg, vote))
    print('  簇%-5d %3d张 → %-4s 占%.0f%% 间隔%.3f  %s'
          % (cid, len(mem[cid]), pred, share * 100, marg, vote))

L = ['# 有监督归属实验（留一验证）\n',
     '样本 = 真值表里 %d 个已确认头图。**所有结果都是留一/留一簇**，没有自证。\n'
     % len(y),
     '\n## 一、逐张归属（留一）\n',
     '\n| 方法 | 总准确率 | ' + ' | '.join(PEOPLE) + ' |',
     '|---|---|' + '---|' * len(PEOPLE)]
for name, v in res.items():
    if name.startswith('cluster_'):
        continue
    L.append('| %s | **%.1f%%** | %s |'
             % (name, v['acc'] * 100,
                ' | '.join('%.0f%%' % (v['per'][p] * 100) if p in v['per'] else '—'
                           for p in PEOPLE)))
L.append('\n- 参考：之前用 118 个锚点算过的 SigLIP 类中心留一是 92.4%，'
         '这里样本扩到 159 张（清凝 83、老君 40）后再看一次。\n')
L.append('\n## 二、逐簇归属（把被测簇整个剔除后再判）\n')
L.append('\n| 模型 | 正确数 | 说明 |')
L.append('|---|---|---|')
for model in ('centroid', 'logreg'):
    v = res['cluster_%s' % model]
    L.append('| %s | %d/%d | %s |'
             % ('原始类中心' if model == 'centroid' else '逻辑回归(C=0.05)',
                v['correct'], v['total'],
                '把簇里所有成员从训练集剔除，再用其余样本训练后给整簇投票'))
L.append('\n## 三、应用到未确认大簇（逻辑回归，仅供参考）\n')
L.append('\n| 簇 | 张数 | 判为 | 占比 | 边界间隔 | 票型 |')
L.append('|---|---|---|---|---|---|')
for cid, n, pred, share, marg, vote in rows:
    L.append('| %d | %d | %s | %.0f%% | %.3f | %s |'
             % (cid, n, pred, share * 100, marg,
                '、'.join('%s%d' % (k, v) for k, v in vote.items())))
io.open('chars/头图聚类/有监督归属实验.md', 'w', encoding='utf-8').write('\n'.join(L))
print('\n-> chars/头图聚类/有监督归属实验.md')
