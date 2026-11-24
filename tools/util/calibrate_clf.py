# -*- coding: utf-8 -*-
"""留一校准：融合分类器的置信度能不能当弃权信号？（用 LOO 预测，不是训练集）"""
import io
import json
import os

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}

e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
Xe = np.load('data/tmp/emb_eva02_r224.npy')
ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
eidx = {k: i for i, k in enumerate(ef)}
norm = lambda A: A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
X = np.hstack([norm(np.array([e[idx[h]] for h in heads])),
               norm(np.array([Xe[eidx[h]] for h in heads]))])
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[os.path.basename(en['file'].replace('\\', '/'))] = p
lab = np.array([hidx[k] for k in who if k in hidx])
y = np.array([who[os.path.basename(heads[i])] for i in lab])

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import LeaveOneOut

loo = LeaveOneOut()
pred, conf = [], []
for tr, te in loo.split(lab):
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000, C=0.05))
    clf.fit(X[lab[tr]], y[tr])
    pr = clf.predict_proba(X[lab[te]])[0]
    pred.append(clf.classes_[int(np.argmax(pr))])
    conf.append(float(pr.max()))
pred = np.array(pred)
conf = np.array(conf)
print('LOO 总准确率 %.1f%%' % ((pred == y).mean() * 100))
print('\n按 LOO 置信度分档：')
print('  档位        张数   准确率')
for lo, hi in [(0.0, 0.6), (0.6, 0.8), (0.8, 0.9), (0.9, 0.95), (0.95, 1.01)]:
    m = (conf >= lo) & (conf < hi)
    if m.sum():
        print('  %.2f–%.2f  %4d   %5.1f%%' % (lo, hi, m.sum(),
                                             (pred[m] == y[m]).mean() * 100))
    else:
        print('  %.2f–%.2f  %4d   —' % (lo, hi, 0))
# 覆盖-准确率曲线：只看置信≥阈值的
print('\n只看置信≥阈值（覆盖/准确）：')
for thr in (0.6, 0.7, 0.8, 0.9, 0.95):
    m = conf >= thr
    if m.sum():
        print('  ≥%.2f：覆盖 %3d/%d（%.0f%%），准确 %.1f%%'
              % (thr, m.sum(), len(y), 100 * m.mean(), (pred[m] == y[m]).mean() * 100))
json.dump({'acc': float((pred == y).mean()),
           'curve': {str(t): [int((conf >= t).sum()), len(y),
                              float((pred[conf >= t] == y[conf >= t]).mean())]
                     for t in (0.6, 0.7, 0.8, 0.9, 0.95)}},
          io.open('data/tmp/clf_calibration.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
