# -*- coding: utf-8 -*-
"""用唯一真值表验证三个嵌入模型的区分力（更完整的一版）。

对每个模型给出：
  1. 留一 1-NN（余弦）总准确率 + 每人准确率 + 混淆矩阵
  2. 留一最近类中心（平均向量）准确率
  3. 逐条错分明细（哪张被判成谁，相似度多少）
  4. 域内外拆分：heads_v4 出的锚点 vs 用户上传参考图（面板级截图，属域外）
  5. 「不像自己」检出：留一最高相似度低于阈值的样本

产物：chars/真值表验证.png（交付）、data/tmp/verify_full.json
"""
import io
import json
import os

import numpy as np

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
matplotlib.rcParams['axes.unicode_minus'] = False

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
PEOPLE = ['清凝', '老君', '无限', '玄离']
MODELS = [('CLIP ViT-B/32', 'data/tmp/emb_clipvitbasepatch32', 'clipvitbasepatch32'),
          ('DINOv2-small', 'data/tmp/emb_dinov2small', 'dinov2small'),
          ('SigLIP-B/16-224', 'data/tmp/emb_siglipbasepatch16224',
           'siglipbasepatch16224')]
THRESH = 0.70

final = json.load(open('data/truth_final.json', encoding='utf-8'))
anchors = []
for p in PEOPLE:
    for e in final['person'][p]['entries']:
        if os.path.exists(e['file']):
            anchors.append((e['file'], p, e['file'].startswith('chars/temp/heads_v4/')))
        else:
            print('缺文件（跳过）：%s' % e['file'])
print('锚点 %d 个（heads_v4 %d / 参考图 %d）'
      % (len(anchors), sum(1 for a in anchors if a[2]),
         sum(1 for a in anchors if not a[2])))

out = {}
rows = []
for name, base, tag in MODELS:
    if not os.path.exists(base + '.npy'):
        print('跳过 %s（缺 %s.npy）' % (name, base))
        continue
    emb = np.load(base + '.npy')
    files = json.load(open(base + '.json', encoding='utf-8'))
    ex = 'data/tmp/emb_extra_%s.npy' % tag
    if os.path.exists(ex):
        emb = np.vstack([emb, np.load(ex)])
        files = files + json.load(open(ex.replace('.npy', '.json'), encoding='utf-8'))
    idx = {f: i for i, f in enumerate(files)}
    E = emb / np.linalg.norm(emb, axis=1, keepdims=True)

    use = [(f, p, inch4) for f, p, inch4 in anchors if f in idx]
    ids = np.array([idx[f] for f, _, _ in use])
    ys = np.array([p for _, p, _ in use])
    V = E[ids]
    S = V @ V.T
    np.fill_diagonal(S, -9)

    nn = S.argmax(axis=1)
    cm = {p: {q: 0 for q in PEOPLE} for p in PEOPLE}
    mism = []
    maxsim = []
    for i in range(len(use)):
        pred = ys[nn[i]]
        cm[ys[i]][pred] += 1
        maxsim.append(float(S[i, nn[i]]))
        if pred != ys[i]:
            mism.append({'file': use[i][0], 'truth': ys[i], 'pred': pred,
                         'sim': round(float(S[i, nn[i]]), 3),
                         'in_heads_v4': bool(use[i][2])})
    acc = float((nn == np.array([PEOPLE.index(p) for p in ys])).mean()) \
        if False else float(sum(cm[p][p] for p in PEOPLE) / len(use))

    # 留一最近类中心
    cen_ok = 0
    for i in range(len(use)):
        cen = {}
        for p in PEOPLE:
            m = [j for j in range(len(use)) if ys[j] == p and j != i]
            if not m:
                continue
            v = V[m].mean(axis=0)
            cen[p] = float(V[i] @ (v / (np.linalg.norm(v) + 1e-9)))
        if cen and max(cen, key=cen.get) == ys[i]:
            cen_ok += 1

    # 域内外拆分
    def acc_of(mask):
        sub = [i for i in range(len(use)) if mask(use[i])]
        if not sub:
            return None
        return round(sum(1 for i in sub if ys[nn[i]] == ys[i]) / len(sub), 3)

    per = {}
    for p in PEOPLE:
        tot = sum(cm[p].values())
        per[p] = {'n': tot, 'ok': cm[p][p],
                  'acc': round(cm[p][p] / tot, 3) if tot else None}
    weak = [{'file': use[i][0], 'person': ys[i], 'max_sim': round(maxsim[i], 3)}
            for i in range(len(use)) if maxsim[i] < THRESH]

    av_h4 = acc_of(lambda u: u[2])
    av_ref = acc_of(lambda u: not u[2])
    out[name] = {'overall_1nn': round(acc, 4), 'overall_centroid':
                 round(cen_ok / len(use), 4), 'n': len(use), 'per': per,
                 'cm': cm, 'mismatches': mism,
                 'acc_heads_v4': av_h4, 'acc_refs': av_ref,
                 'unlike_self(<%.2f)' % THRESH: weak}
    rows.append((name, out[name]))

    print('\n=== %s（%d 锚点）===' % (name, len(use)))
    print('  留一 1-NN %.1f%%   留一最近类中心 %.1f%%'
          % (acc * 100, cen_ok / len(use) * 100))
    print('  域内 heads_v4 %.1f%%（%d 张）   域外参考图 %.1f%%（%d 张）'
          % ((av_h4 or 0) * 100, sum(1 for u in use if u[2]),
             (av_ref or 0) * 100, sum(1 for u in use if not u[2])))
    for p in PEOPLE:
        if per[p]['n']:
            print('   %-4s %d/%d = %.0f%%' % (p, per[p]['ok'], per[p]['n'],
                                              per[p]['acc'] * 100))
    print('  错分 %d 条：' % len(mism))
    for m in mism:
        print('     %-42s 真=%s → 判=%s（%.3f）%s'
              % (m['file'], m['truth'], m['pred'], m['sim'],
                 '' if m['in_heads_v4'] else ' [域外参考图]'))
    if weak:
        print('  不像自己（最高相似度 < %.2f）%d 条：' % (THRESH, len(weak)))
        for w in weak[:12]:
            print('     %-42s %s  %.3f' % (w['file'], w['person'], w['max_sim']))

json.dump(out, open('data/tmp/verify_full.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---------- 图 ----------
fig, axes = plt.subplots(1, 4, figsize=(21, 5.4))
ax = axes[0]
xs = np.arange(len(PEOPLE))
for i, (nm, r) in enumerate(rows):
    vals = [r['per'][p]['acc'] * 100 if r['per'][p]['acc'] is not None else 0
            for p in PEOPLE]
    ax.bar(xs + (i - 1) * 0.27, vals, 0.27, label='%s（总 %.0f%%）'
           % (nm, r['overall_1nn'] * 100))
ax.set_xticks(xs)
ax.set_xticklabels(PEOPLE)
ax.set_ylabel('留一 1-NN 准确率 %')
ax.set_ylim(0, 108)
ax.set_title('用唯一真值表（%d 锚点）验证' % len(anchors))
ax.legend(fontsize=9, loc='upper right')
ax.grid(axis='y', alpha=.25)
for i, (nm, r) in enumerate(rows):
    ax = axes[i + 1]
    cm = r['cm']
    M = np.array([[cm[p][q] for q in PEOPLE] for p in PEOPLE], dtype=float)
    Mn = M / np.maximum(M.sum(axis=1, keepdims=True), 1)
    ax.imshow(Mn, cmap='Blues', vmin=0, vmax=1)
    for a in range(4):
        for b in range(4):
            ax.text(b, a, '%d\n%.0f%%' % (M[a, b], Mn[a, b] * 100),
                    ha='center', va='center', fontsize=9,
                    color='white' if Mn[a, b] > .55 else '#222')
    ax.set_xticks(range(4))
    ax.set_xticklabels(PEOPLE, fontsize=9)
    ax.set_yticks(range(4))
    ax.set_yticklabels(PEOPLE, fontsize=9)
    ax.set_title('%s  1-NN %.0f%% / 类中心 %.0f%%'
                 % (nm.split(' ')[0], r['overall_1nn'] * 100,
                    r['overall_centroid'] * 100))
plt.tight_layout()
plt.savefig('chars/真值表验证.png', dpi=110)
print('\n-> chars/真值表验证.png')
