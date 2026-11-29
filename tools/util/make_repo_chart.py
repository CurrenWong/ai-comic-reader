# -*- coding: utf-8 -*-
"""生成 GitHub 展示图（纯数据，不含任何原书素材）：

  docs/img/truth_distribution.png —— 真值表分布（条数/覆盖页数）
"""
import io
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
os.makedirs('docs/img', exist_ok=True)

for cand in [r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf']:
    if os.path.exists(cand):
        font_manager.fontManager.addfont(cand)
        plt.rcParams['font.family'] = font_manager.FontProperties(fname=cand).get_name()
        break
plt.rcParams['axes.unicode_minus'] = False

T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
order = ['清凝', '老君', '无限', '玄离', '明王', '未知角色']
names = [p for p in order if p in T['person']]
cnt = [len(T['person'][p].get('entries') or []) for p in names]
pg = [len({e.get('page') for e in (T['person'][p].get('entries') or [])}) for p in names]

fig, ax = plt.subplots(figsize=(9.2, 4.6), dpi=200)
x = range(len(names))
b1 = ax.bar([i - 0.19 for i in x], cnt, 0.38, label='标注条目数', color='#4C78A8')
b2 = ax.bar([i + 0.19 for i in x], pg, 0.38, label='覆盖页数', color='#F58518')
for bars in (b1, b2):
    for r in bars:
        ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 1.2,
                str(int(r.get_height())), ha='center', va='bottom', fontsize=9)
ax.set_xticks(list(x))
ax.set_xticklabels(names, fontsize=11)
ax.set_ylabel('数量', fontsize=10)
ax.set_title('唯一真值表 data/truth_final.json：人工确认的角色归属（合计 %d 条）' % sum(cnt),
             fontsize=12, pad=12)
ax.legend(frameon=False, fontsize=10)
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.grid(axis='y', alpha=0.25)
fig.tight_layout()
out = 'docs/img/truth_distribution.png'
fig.savefig(out)
print('输出 %s（%d 字节）' % (out, os.path.getsize(out)))
