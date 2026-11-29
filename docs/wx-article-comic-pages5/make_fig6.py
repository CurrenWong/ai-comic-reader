# -*- coding: utf-8 -*-
"""fig6：三个模型各自表现 + 集成口径对比。

数据来源（仓库实测）：
- 各模型单独留一 1-NN（206 锚点 / 4 类）：SigLIP 92.2%、CLIP 87.9%、DINOv2 80.1%（docs/FINDINGS.md）
- 集成口径自检（239 锚点）：top3 84.9%、whiten 85.8%、ensemble 90.8%（data/tmp/id_*.jsonl.summary.json）
- AUC（正=该角色 / 负=其余）：top3 0.932 → whiten 0.970 → ensemble 0.976（step06b 文件头实测注记）
"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ART = os.path.dirname(os.path.abspath(__file__))  # 脚本所在目录
FIG = os.path.join(ART, 'figs')

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
BG, INK, GREY = '#FBF8F3', '#22252B', '#8A8F98'
SIG, CLIP, DINO = '#1F3BE0', '#2E9E6B', '#FF6B4A'

fig, axes = plt.subplots(1, 2, figsize=(13.6, 6.0), dpi=190, facecolor=BG,
                         gridspec_kw={'width_ratios': [1.35, 1]})

# ---- 左：分角色 × 三模型 ----
ax = axes[0]
chars = ['清凝', '老君', '无限', '玄离', '总体']
sig = [97.8, 89.4, 85.1, 91.3, 92.2]
clp = [97.8, 78.7, 80.9, 82.6, 87.9]
dno = [89.9, 70.2, 87.2, 47.8, 80.1]
import numpy as np
x = np.arange(len(chars))
w = 0.26
ax.bar(x - w, sig, w, label='SigLIP-B/16-224（768 维）', color=SIG, zorder=3)
ax.bar(x, clp, w, label='CLIP ViT-B/32（512 维）', color=CLIP, zorder=3)
ax.bar(x + w, dno, w, label='DINOv2-small（384 维）', color=DINO, zorder=3)
for i, v in enumerate(dno):
    if v < 60:
        ax.text(i + w, v + 2, '崩', ha='center', fontsize=13, color=DINO, fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels(chars, fontsize=14, color=INK)
ax.set_ylim(0, 108)
ax.set_yticks([])
ax.legend(frameon=False, fontsize=11.5, labelcolor=INK, loc='lower left', ncol=1)
for s in ('top', 'right', 'left'):
    ax.spines[s].set_visible(False)
ax.spines['bottom'].set_color('#D9D2C4')
ax.tick_params(length=0)
ax.grid(axis='y', color='#E7E1D5', lw=1, zorder=0)
ax.set_axisbelow(True)
ax.set_title('单模型留一判对率（206 锚点 / 4 类）', fontsize=15.5, color=INK,
             fontweight='bold', pad=12, loc='left')

# ---- 右：集成口径 ----
ax2 = axes[1]
names = ['只取\ntop3 均值', '白化后\ntop3 均值', '三模型集成\n+ 分位门限']
acc = [84.9, 85.8, 90.8]
auc = [0.932, 0.970, 0.976]
cols = [GREY, CLIP, SIG]
b = ax2.bar(range(3), acc, color=cols, width=0.5, zorder=3)
for i, (bb, v, a) in enumerate(zip(b, acc, auc)):
    ax2.text(bb.get_x() + bb.get_width() / 2, v + 1.2, '%.1f%%' % v, ha='center',
             fontsize=17, color=INK, fontweight='bold')
    ax2.text(bb.get_x() + bb.get_width() / 2, 6, 'AUC %.3f' % a, ha='center',
             fontsize=12.5, color='white', fontweight='bold')
ax2.set_xticks(range(3))
ax2.set_xticklabels(names, fontsize=13, color=INK)
ax2.set_ylim(0, 104)
ax2.set_yticks([])
for s in ('top', 'right', 'left'):
    ax2.spines[s].set_visible(False)
ax2.spines['bottom'].set_color('#D9D2C4')
ax2.tick_params(length=0)
ax2.grid(axis='y', color='#E7E1D5', lw=1, zorder=0)
ax2.set_axisbelow(True)
ax2.set_title('同一批锚点，三种判定口径（239 锚点自检）', fontsize=15.5, color=INK,
              fontweight='bold', pad=12, loc='left')

fig.text(0.02, 0.015, '数据：docs/FINDINGS.md（单模型留一）· data/tmp/id_*.summary.json（集成自检）',
         fontsize=11, color=GREY)
fig.tight_layout(rect=(0, 0.045, 1, 1))
fig.savefig(os.path.join(FIG, 'fig6_models.png'), facecolor=BG, bbox_inches='tight')
plt.close(fig)
print('fig6_models.png %.0f KB' % (os.path.getsize(os.path.join(FIG, 'fig6_models.png')) / 1024))
