# -*- coding: utf-8 -*-
"""更新唯一真值表的无限条目，并用三个嵌入模型做留一 1-NN 验证。

无限（用户点名，heads_v4）：
  后给 10 张 0708_4_1 0708_5_1 0707_5_1 0748_5_1 0750_4_1 0749_5_2
          0785_5_1 0960_2_1 0540_1_1 0964_4_1
  先给 11 张中 heads_v4 有的 4 张：0228_1_1 0220_4_1 0542_2_1 0513_5_1
  （另 6 张 0230_2_1 0219_1_1 0514_2_1 0512_5_1 0514_4_1 0542_5_1 只有
    chars/heads/ 旧版，本次按"用 headv4"不纳入，但保留在真值表里）
  外加用户上传的 4 张参考图（无限）

验证：锚点 = 四人全部有嵌入的样本，逐张找最近邻(排除自己)，看是否同一人。
输出：data/tmp/siglip_verify.png、data/tmp/verify_report.json
"""
import io
import json
import os
import sys
from collections import Counter

import numpy as np

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
matplotlib.rcParams['axes.unicode_minus'] = False

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

PEOPLE = ['清凝', '老君', '无限', '玄离']
H4 = 'chars/temp/heads_v4/'

NEW = ['0708_4_1', '0708_5_1', '0707_5_1', '0748_5_1', '0750_4_1',
       '0749_5_2', '0785_5_1', '0960_2_1', '0540_1_1', '0964_4_1']
EARLY_IN_H4 = ['0228_1_1', '0220_4_1', '0542_2_1', '0513_5_1']
EARLY_ONLY_OLD = ['0230_2_1', '0219_1_1', '0514_2_1', '0512_5_1',
                  '0514_4_1', '0542_5_1']
REFS = ['data/refs/wuxian_L1.jpg', 'data/refs/wuxian_L2.jpg',
        'data/refs/wuxian_L3.jpg', 'data/refs/wuxian_L4.jpg']

desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

final = json.load(open('data/truth_final.json', encoding='utf-8'))

# ---------- 1. 更新真值表里的无限 ----------
wux_entries = []
for n in NEW + EARLY_IN_H4:
    f = H4 + n + '.jpg'
    if not os.path.exists(f):
        continue
    wux_entries.append({'file': f, 'person': '无限', 'page': page_of.get(f),
                        'desc': desc_of.get(f, ''), 'source': '用户点名(heads_v4)',
                        'confirmed_panel': True})
for f in REFS:
    if os.path.exists(f):
        wux_entries.append({'file': f, 'person': '无限', 'page': None,
                            'desc': '用户上传的无限参考图', 'source': '用户上传',
                            'confirmed_panel': True})
# 只有旧目录版本的那 6 张：登记进真值表但不参与嵌入验证
for n in EARLY_ONLY_OLD:
    f = 'chars/heads/' + 'p' + n + '.jpg'
    if os.path.exists(f):
        wux_entries.append({'file': f, 'person': '无限', 'page': int(n[:4]),
                            'desc': '', 'source': '用户点名(仅chars/heads旧版)',
                            'confirmed_panel': True})

final['person']['无限']['entries'] = wux_entries
final['person']['无限']['files'] = [e['file'] for e in wux_entries]
final['person']['无限']['n'] = len(wux_entries)
pg = sorted({e['page'] for e in wux_entries if e['page']})
final['person']['无限']['pages'] = pg
final['person']['无限']['page_count'] = len(pg)
final['total'] = sum(final['person'][p]['n'] for p in PEOPLE)
final['note'] = ('唯一真值表：清凝/老君/玄离 各 10 张（用户确认图）＋ 无限 '
                  '%d 张（用户点名 %d 张 heads_v4 + %d 张仅旧版 + %d 张上传参考图）。'
                  % (len(wux_entries), len(NEW) + len(EARLY_IN_H4),
                     len(EARLY_ONLY_OLD), len(REFS)))
json.dump(final, open('data/truth_final.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('真值表已更新：无限 %d 张（其中 heads_v4 %d 张参与嵌入验证）'
      % (len(wux_entries), len(NEW) + len(EARLY_IN_H4)))
for p in PEOPLE:
    print('  %-4s %2d 张' % (p, final['person'][p]['n']))

# ---------- 2. 三模型留一 1-NN 验证 ----------
MODELS = [('CLIP ViT-B/32', 'data/tmp/emb_clipvitbasepatch32', 'clipvitbasepatch32'),
          ('DINOv2-small', 'data/tmp/emb_dinov2small', 'dinov2small'),
          ('SigLIP-B/16-224', 'data/tmp/emb_siglipbasepatch16224',
           'siglipbasepatch16224')]

anchors = []
for p in PEOPLE:
    for e in final['person'][p]['entries']:
        anchors.append((e['file'], p))

report = {}
cmats = {}
for name, base, tag in MODELS:
    emb = np.load(base + '.npy')
    files = json.load(open(base + '.json', encoding='utf-8'))
    # 合并补算的嵌入（chars/heads 旧版图 + 上传参考图）
    ex_npy = 'data/tmp/emb_extra_%s.npy' % tag
    if os.path.exists(ex_npy):
        ex = np.load(ex_npy)
        exf = json.load(open(ex_npy.replace('.npy', '.json'), encoding='utf-8'))
        emb = np.vstack([emb, ex])
        files = files + exf
    idx = {f: i for i, f in enumerate(files)}
    E = emb / np.linalg.norm(emb, axis=1, keepdims=True)

    pairs = [(f, p) for f, p in anchors if f in idx]
    if not pairs:
        continue
    ids = np.array([idx[f] for f, _ in pairs])
    ys = [p for _, p in pairs]
    V = E[ids]
    S = V @ V.T
    np.fill_diagonal(S, -9)
    nn = S.argmax(axis=1)
    cm = {p: {q: 0 for q in PEOPLE} for p in PEOPLE}
    for i, j in enumerate(nn):
        cm[ys[i]][ys[j]] += 1
    per = {}
    for p in PEOPLE:
        tot = sum(cm[p].values())
        per[p] = {'n': tot, 'ok': cm[p][p],
                   'acc': round(cm[p][p] / tot, 3) if tot else None}
    acc = sum(per[p]['ok'] for p in PEOPLE) / max(1, len(ys))
    report[name] = {'overall': round(acc, 4), 'per': per, 'cm': cm, 'n': len(ys)}
    cmats[name] = cm
    print('\n%s（%d 个锚点）总 1-NN %.1f%%' % (name, len(ys), acc * 100))
    for p in PEOPLE:
        if per[p]['n']:
            wrong = '、'.join('%s=%d' % (q, v) for q, v in cm[p].items()
                              if q != p and v)
            print('   %-4s %d/%d = %.1f%%  %s'
                  % (p, per[p]['ok'], per[p]['n'], per[p]['acc'] * 100, wrong))

json.dump(report, open('data/tmp/verify_report.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---------- 3. 出图：混淆矩阵 + 每人准确率 ----------
fig, axes = plt.subplots(1, 4, figsize=(20, 5.2))
ax = axes[0]
names = list(report.keys())
xs = np.arange(len(PEOPLE))
for i, nm in enumerate(names):
    r = report[nm]
    vals = [r['per'][p]['acc'] * 100 if r['per'][p]['acc'] is not None else 0
            for p in PEOPLE]
    ax.bar(xs + (i - 1) * 0.26, vals, 0.26, label=nm)
ax.set_xticks(xs)
ax.set_xticklabels(PEOPLE)
ax.set_ylabel('留一 1-NN 准确率 %')
ax.set_ylim(0, 105)
ax.set_title('四人锚点上的 1-NN 准确率')
ax.legend(fontsize=9)
ax.grid(axis='y', alpha=.25)

for i, nm in enumerate(names):
    ax = axes[i + 1]
    cm = cmats[nm]
    M = np.array([[cm[p][q] for q in PEOPLE] for p in PEOPLE], dtype=float)
    Mn = M / np.maximum(M.sum(axis=1, keepdims=True), 1)
    ax.imshow(Mn, cmap='Blues')
    for r in range(4):
        for c in range(4):
            ax.text(c, r, '%d\n%.0f%%' % (M[r, c], Mn[r, c] * 100),
                    ha='center', va='center', fontsize=9,
                    color='white' if Mn[r, c] > .5 else '#222')
    ax.set_xticks(range(4))
    ax.set_xticklabels(PEOPLE, fontsize=9)
    ax.set_yticks(range(4))
    ax.set_yticklabels(PEOPLE, fontsize=9)
    ax.set_title('%s 混淆矩阵' % nm)

plt.tight_layout()
plt.savefig('data/tmp/siglip_verify.png', dpi=110)
print('\n-> data/tmp/siglip_verify.png')
