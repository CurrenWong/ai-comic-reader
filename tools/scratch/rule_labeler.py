# -*- coding: utf-8 -*-
"""可解释的规则标注器：用 Danbooru 标签后验 + 少量判别标签做分类，每张图给证据。

对比：黑盒融合分类器(98.7%) / 原型最近邻(96.2%) / 标签规则(?)
留一验证时**标签选择也在训练折里做**，避免泄漏。
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']

heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')     # 3414×10861
sep = json.load(io.open('data/tmp/tag_separation.json', encoding='utf-8'))
tag_names = sep['avail']
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    p = r.split(',')
    tag_ids.append(p[1])
tidx = {t: i for i, t in enumerate(tag_ids)}

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[os.path.basename(en['file'].replace('\\', '/'))] = p
lab = [(hidx[f], who[f]) for f in who if f in hidx]
y = np.array([q for _, q in lab])
lab_idx = np.array([i for i, _ in lab])
print('验证样本 %d，候选标签 %d' % (len(lab), len(tag_names)))

from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import LeaveOneOut

loo = LeaveOneOut()
NTAG = 24
all_cols = np.array([tidx[t] for t in tag_names])


def select_tags(train_idx, k=NTAG):
    """在训练折里挑分离度最高的 k 个标签（用中位差，避免长尾噪声）。"""
    sub = P[lab_idx[train_idx]]
    ys = y[train_idx]
    scores = []
    for c in all_cols:
        v = sub[:, c]
        meds = [np.median(v[ys == p]) for p in PEOPLE]
        scores.append((c, max(meds) - min(meds)))
    scores.sort(key=lambda x: -x[1])
    return np.array([c for c, _ in scores[:k]])


pred = np.empty(len(lab), dtype=object)
evid = []
for tr, te in loo.split(np.arange(len(lab))):
    cols = select_tags(tr)
    Xtr = P[lab_idx[tr]][:, cols]
    Xte = P[lab_idx[te]][:, cols]
    clf = LogisticRegression(max_iter=5000, C=1.0)
    clf.fit(Xtr, y[tr])
    pred[te] = clf.predict(Xte)
    proba = clf.predict_proba(Xte)[0]
    contrib = {}
    for c, p in enumerate(clf.classes_):
        contrib[p] = [(tag_ids[j], float(Xte[0, k] * clf.coef_[c, k]))
                      for k, j in enumerate(cols)]
    contrib[p] = sorted(contrib[p], key=lambda z: -z[1])[:4]
    evid.append(contrib)
acc = float((pred == y).mean())
per = {p: float((pred[y == p] == p).mean()) for p in PEOPLE}
print('\n=== 标签规则分类器（LOO，标签在训练折内选）===')
print('  总准确率 %.1f%%   ' % (acc * 100)
      + '  '.join('%s %.0f%%' % (p, per[p] * 100) for p in PEOPLE))
for i in range(len(lab)):
    pass
# 证据示例
print('\n  证据样例（每类取一张判对的）：')
for p in PEOPLE:
    for i in np.where((pred == y) & (y == p))[0][:1]:
        top = ', '.join('%s %+.2f' % (t, v) for t, v in evid[i][p][:3])
        print('    %s：%s' % (p, top))

# 全库应用
cols = select_tags(np.arange(len(lab)))
X = P[:, cols]
clf = LogisticRegression(max_iter=5000, C=1.0).fit(X[lab_idx], y)
lp = clf.predict(X)
lp_conf = clf.predict_proba(X).max(1)
print('\n=== 全库 3414 张的规则判定 ===')
print('  标签分布: %s' % dict(Counter(lp)))
print('  置信 ≥0.9: %d 张；≥0.7: %d 张；<0.7: %d 张'
      % ((lp_conf >= 0.9).sum(), (lp_conf >= 0.7).sum(), (lp_conf < 0.7).sum()))
print('  选中标签（分离度 top %d）: %s'
      % (NTAG, ', '.join(tag_ids[j] for j in cols[:14])))
np.save('data/tmp/rule_pred.npy', np.array([PEOPLE.index(x) for x in lp]))
np.save('data/tmp/rule_conf.npy', lp_conf)
json.dump({'tags': [tag_ids[j] for j in cols],
           'coef': {PEOPLE[c]: {tag_ids[j]: float(clf.coef_[c, k])
                               for k, j in enumerate(cols)}
                    for c in range(len(PEOPLE))},
           'intercept': {PEOPLE[c]: float(clf.intercept_[c]) for c in range(len(PEOPLE))}},
          io.open('data/tmp/rule_model.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/rule_model.json（规则权重，可直接读）')
for p in PEOPLE:
    top = sorted(rule.items(), key=lambda z: -abs(z[1]))[:5] if False else None
print('\n=== 规则权重（每人最有用的 5 条） ===')
for c, p in enumerate(PEOPLE):
    items = sorted(zip([tag_ids[j] for j in cols], clf.coef_[c]),
                   key=lambda z: -z[1])[:5]
    print('  %s: %s' % (p, '  '.join('%s %+.2f' % (t, v) for t, v in items)))
