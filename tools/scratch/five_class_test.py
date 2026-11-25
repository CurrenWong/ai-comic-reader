# -*- coding: utf-8 -*-
"""把 79 张的群当作第 5 个类，做 5 分类留一验证：
   ① 它是"一个真角色"还是"杂类"？ ② 加第 5 类会不会拖坏前四类的准确率？
   ③ 全库重判后，第 5 类会吸收多少张？
"""
import io
import json
import os
from collections import Counter

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
NEW = '新角色A'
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
Xb = np.array([e[idx[h]] for h in heads])
Xe = np.load('data/tmp/emb_eva02_r224.npy')
ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
eidx = {k: i for i, k in enumerate(ef)}
Xe = np.array([Xe[eidx[h]] for h in heads])
norm = lambda A: A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
X = np.hstack([norm(Xb), norm(Xe)])

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[os.path.basename(en['file'].replace('\\', '/'))] = p
big = json.load(io.open('data/tmp/largest_new_char.json', encoding='utf-8'))
for x in big['A_files']:
    who.setdefault(x, NEW)
lab = np.array([hidx[k] for k in who if k in hidx])
y = np.array([who[os.path.basename(heads[i])] for i in lab])
print('样本 %d 张：%s' % (len(y), dict(Counter(y))))

from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

loo = LeaveOneOut()
pred = np.empty(len(y), dtype=object)
for tr, te in loo.split(lab):
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000, C=0.05))
    clf.fit(X[lab[tr]], y[tr])
    pred[te] = clf.predict(X[lab[te]])[0]
acc = float((pred == y).mean())
print('\n=== 5 分类留一（含新角色类）===')
print('  总准确率 %.1f%%' % (acc * 100))
per = {p: float((pred[y == p] == p).mean()) for p in PEOPLE + [NEW]}
print('  逐类：' + '  '.join('%s %.0f%%(%d张)' % (p, per[p] * 100, (y == p).sum())
                             for p in PEOPLE + [NEW]))
print('\n  混淆矩阵（行=真值，列=预测）:')
cls = PEOPLE + [NEW]
print('  %-8s %s' % ('', ' '.join('%-8s' % c for c in cls)))
for a in cls:
    row = [int(((y == a) & (pred == c)).sum()) for c in cls]
    print('  %-8s %s' % (a, ' '.join('%-8d' % v for v in row)))
# 新角色最容易被误判成谁
mis = Counter(pred[y == NEW])
print('\n  新角色判对 %d/%d；判错时落到：%s'
      % (mis.get(NEW, 0), (y == NEW).sum(),
         dict((k, v) for k, v in mis.items() if k != NEW)))

# ---- 全库重判：新类会吸收多少 ----
clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000, C=0.05))
clf.fit(X[lab], y)
pr = clf.predict(X)
print('\n=== 全库 3414 张的 5 分类结果 ===')
print('  %s' % dict(Counter(pr)))
pool = set(json.load(io.open('data/tmp/new_char_candidates.json', encoding='utf-8')))
np.save('data/tmp/pred5.npy', pr)
json.dump({'acc5': acc, 'per': per,
           'dist': dict(Counter(pr)),
           'new_to': dict((k, v) for k, v in mis.items() if k != NEW)},
          io.open('data/tmp/five_class.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
