# -*- coding: utf-8 -*-
"""向量模型（CLIP / DINOv2 / SigLIP）判同人的结果可视化。

产出：
  data/tmp/emb_report.png    三模型 × 三面板（PCA 散点 / 1-NN 混淆矩阵 / 同人-异人相似度分布）
  data/tmp/emb_failures.png  典型误配图（查询 vs 最近邻）
  data/tmp/emb_report.json   全部数字
"""
import io
import json
import os
import sys

import numpy as np

# matplotlib 字体缓存目录单独放，避免与其它进程抢锁导致挂起
os.environ.setdefault('MPLCONFIGDIR',
                      os.path.join(os.path.dirname(os.path.dirname(
                          os.path.dirname(os.path.abspath(__file__)))),
                          'data', 'tmp', 'mplcache'))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
matplotlib.rcParams['axes.unicode_minus'] = False
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

PEOPLE = ['老君', '无限', '玄离', '清凝']
COLORS = {'老君': '#e45756', '无限': '#4c78a8', '玄离': '#54a24b', '清凝': '#b279a2'}

_tf = json.load(open('data/truth_final.json', encoding='utf-8'))
pf = {k: v['files'] for k, v in _tf['person'].items()}
MODELS = [('CLIP ViT-B/32', 'data/tmp/emb_clipvitbasepatch32'),
          ('DINOv2-small', 'data/tmp/emb_dinov2small'),
          ('SigLIP-B/16-224', 'data/tmp/emb_siglipbasepatch16224')]

page_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        page_of.setdefault(h['file'], int(r['page']))

report = {}
figs = {}

for name, base in MODELS:
    emb = np.load(base + '.npy')
    files = json.load(open(base + '.json', encoding='utf-8'))
    idx = {f: i for i, f in enumerate(files)}
    X, ys, fs_all = [], [], []
    for p in PEOPLE:
        for f in pf.get(p, []):
            if f in idx:
                X.append(emb[idx[f]])
                ys.append(p)
                fs_all.append(f)
    X = np.asarray(X, dtype=np.float32)
    y = np.array(ys)
    Xn = X / np.linalg.norm(X, axis=1, keepdims=True)

    # ---- 1-NN 留一：每张图找最近邻（排除自己），看是否同人物
    S = Xn @ Xn.T
    np.fill_diagonal(S, -9)
    nn = S.argmax(axis=1)
    correct = (y[nn] == y)

    # ---- 同人 / 异人 相似度分布
    diff_mask = (y[:, None] != y[None, :]) & (~np.eye(len(y), dtype=bool))
    same_mask = (y[:, None] == y[None, :]) & (~np.eye(len(y), dtype=bool))
    m_same = S[same_mask]
    m_diff = S[diff_mask]

    # ---- 混淆矩阵
    cm = {p: {q: 0 for q in PEOPLE} for p in PEOPLE}
    for i, j in enumerate(nn):
        cm[y[i]][y[j]] += 1

    # ---- 簇心相似度
    cent = {}
    for p in PEOPLE:
        m = y == p
        if m.sum() == 0:
            continue
        c = X[m].mean(axis=0)
        cent[p] = c / np.linalg.norm(c)
    csim = {p: {q: (float(cent[p] @ cent[q]) if p in cent and q in cent else None)
               for q in PEOPLE} for p in PEOPLE}

    # ---- PCA 2D
    Xc = X - X.mean(axis=0)
    U, S2, Vt = np.linalg.svd(Xc, full_matrices=False)
    xy = Xc @ Vt[:2].T

    acc = float(correct.mean())
    # 最优阈值下的同/异分离度（balanced acc），排序+二分，勿暴力遍历
    s_same = np.sort(m_same)
    s_diff = np.sort(m_diff)
    cand = np.unique(s_same)[::-1]
    n_same_ge = len(s_same) - np.searchsorted(s_same, cand, side='left')
    n_diff_lt = np.searchsorted(s_diff, cand, side='left')
    bal = (n_same_ge / len(s_same) + n_diff_lt / len(s_diff)) / 2
    k = int(np.argmax(bal))
    best = (float(bal[k]), float(cand[k]))
    # 同人物内部最近邻准确率（更严格的指标：同人里是否互为最近）
    report[name] = {
        'n': int(len(y)),
        'nn_acc': round(acc, 4),
        'nn_acc_每人物': {p: (round(float(correct[y == p].mean()), 3)
                              if (y == p).sum() else None) for p in PEOPLE},
        '同人相似度均值': round(float(m_same.mean()), 4),
        '异人相似度均值': round(float(m_diff.mean()), 4),
        '最优阈值': round(float(best[1]), 4),
        '阈值下平衡准确率': round(float(best[0]), 4),
        '簇心相似度': {p: {q: (round(v, 3) if v is not None else None)
                           for q, v in csim[p].items()} for p in PEOPLE},
        '混淆': {p: cm[p] for p in PEOPLE},
    }
    figs[name] = (xy, y, nn, correct, m_same, m_diff, csim, cm, fs_all)

    print('%-16s n=%d  1-NN=%.1f%%  同人μ=%.3f 异人μ=%.3f  平衡准确率=%.1f%%'
          % (name, len(y), acc * 100, m_same.mean(), m_diff.mean(), best[0] * 100))
    for p in PEOPLE:
        top = sorted(cm[p].items(), key=lambda kv: -kv[1])[:2]
        print('    %-3s 自身命中 %d/%d，前二混淆 %s'
              % (p, cm[p][p], int((y == p).sum()),
                 '、'.join('%s=%d' % (k, v) for k, v in top if v and k != p)))

json.dump(report, open('data/tmp/emb_report.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---------------- 画三联图 ----------------
fig, axes = plt.subplots(3, len(MODELS), figsize=(5.4 * len(MODELS), 12))
for ci, (name, _) in enumerate(MODELS):
    xy, y, nn, correct, m_same, m_diff, csim, cm, fs_all = figs[name]

    ax = axes[0, ci]
    for p in PEOPLE:
        m = y == p
        ax.scatter(xy[m, 0], xy[m, 1], s=8, c=COLORS[p], label=p, alpha=.75)
    bad = ~correct
    ax.scatter(xy[bad, 0], xy[bad, 1], s=34, facecolors='none',
               edgecolors='#111', linewidths=.7)
    ax.set_title('%s\nPCA 散点（黑圈 = 1-NN 配错 %d 张）' % (name, bad.sum()),
                 fontsize=11)
    ax.set_xticks([]); ax.set_yticks([])
    if ci == 0:
        ax.legend(markerscale=3, fontsize=9)

    ax = axes[1, ci]
    M = np.array([[cm[p][q] for q in PEOPLE] for p in PEOPLE], dtype=float)
    Mn = M / M.sum(axis=1, keepdims=True)
    im = ax.imshow(Mn, cmap='Blues')
    for i in range(4):
        for j in range(4):
            ax.text(j, i, '%d\n%.0f%%' % (M[i, j], Mn[i, j] * 100),
                    ha='center', va='center', fontsize=9,
                    color='white' if Mn[i, j] > .5 else '#222')
    ax.set_xticks(range(4)); ax.set_xticklabels(PEOPLE, fontsize=9)
    ax.set_yticks(range(4)); ax.set_yticklabels(PEOPLE, fontsize=9)
    ax.set_title('1-NN 混淆矩阵（行=真实，列=最近邻）', fontsize=11)

    ax = axes[2, ci]
    bins = np.linspace(min(m_same.min(), m_diff.min()),
                       max(m_same.max(), m_diff.max()), 60)
    ax.hist(m_diff, bins=bins, color='#bbb', alpha=.85, label='异人 %d 对' % len(m_diff))
    ax.hist(m_same, bins=bins, color='#e45756', alpha=.75, label='同人 %d 对' % len(m_same))
    ax.set_title('相似度分布：同人 %.3f vs 异人 %.3f'
                 % (m_same.mean(), m_diff.mean()), fontsize=11)
    ax.legend(fontsize=9)
plt.tight_layout()
plt.savefig('data/tmp/emb_report.png', dpi=110)
print('-> data/tmp/emb_report.png')

# ---------------- 误配画廊 ----------------
name = MODELS[0][0]
xy, y, nn, correct, m_same, m_diff, csim, cm, fs_all = figs[name]
rows = []
for p in PEOPLE:
    idxs = [i for i in range(len(y)) if y[i] == p and not correct[i]][:6]
    for i in idxs:
        rows.append((p, fs_all[i], fs_all[nn[i]], y[nn[i]]))
C = 6
nr = (len(rows) + C - 1) // C
CW, CH = 190, 210
sheet = Image.new('RGB', (CW * C, (CH + 26) * nr), (255, 255, 255))
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
except Exception:
    font = ImageFont.load_default()
for i, (p, f, fn, pn) in enumerate(rows):
    x = (i % C) * CW
    yv = (i // C) * (CH + 26)
    for j, (f2, lab) in enumerate(((f, '查询'), (fn, '最近邻'))):
        if os.path.exists(f2):
            im = Image.open(f2).convert('RGB')
            im.thumbnail((CW - 16, CH - 16))
            sheet.paste(im, (x + j * (CW // 2) + 4, yv + 4))
    d.text((x + 4, yv + CH), '%s p%s → %s p%s' % (p, page_of.get(f, '?'),
                                                   pn, page_of.get(fn, '?')),
           fill=(190, 0, 0), font=font)
sheet.save('data/tmp/emb_failures.png')
print('-> data/tmp/emb_failures.png（%d 例误配）' % len(rows))

# Windows 上 matplotlib 退出时会去写字体缓存，若别的进程占着锁就会挂起
sys.stdout.flush()
os._exit(0)
