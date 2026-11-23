# -*- coding: utf-8 -*-
"""相对口径的簇分组：把「同人跨簇」与「异人跨簇」两条相似度带标出来，再看能否分。

关键发现（前一步诊断）：SigLIP 相似度在本库饱和，
绝对阈值（>=0.9）无法判断同人。只有相对比较（argmax）有效。
本脚本用**图像层面**的跨簇相似度重新标定两条带。
产物：chars/头图聚类/簇相似度分组.md
"""
import io
import json
import os
from collections import defaultdict

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist

os.chdir(r'D:\Project\AI_comic_reader')
PEOPLE = ['清凝', '老君', '无限', '玄离']
H4 = 'chars/temp/heads_v4/'


def load(tag):
    e = np.load('data/tmp/emb_%s.npy' % tag)
    f = [x.replace('\\', '/') for x in json.load(io.open('data/tmp/emb_%s.json' % tag,
                                                        encoding='utf-8'))]
    ex = 'data/tmp/emb_extra_%s.npy' % tag
    if os.path.exists(ex):
        e = np.vstack([e, np.load(ex)])
        f += [x.replace('\\', '/') for x in json.load(
            io.open(ex.replace('.npy', '.json'), encoding='utf-8'))]
    return {k: i for i, k in enumerate(f)}, e / np.linalg.norm(e, axis=1, keepdims=True)


si_idx, si = load('siglipbasepatch16224')
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ORIG_SRC = ('确认图(679ac59种子)', '用户点名(heads_v4)')
orig = [e['file'].replace('\\', '/') for p in PEOPLE
        for e in final['person'][p]['entries']
        if e['file'].startswith(H4) and e['source'] in ORIG_SRC]
Z = np.vstack([np.array([si[si_idx[f]] for f in heads]),
               np.array([si[si_idx[f]] for f in orig])])
lab = fcluster(linkage(pdist(Z, metric='cosine'), method='average'),
               t=0.10, criterion='distance')
mem = defaultdict(list)
for i, l in enumerate(lab[:len(heads)]):
    mem[l].append(heads[i])
# 每张头图的嵌入
E = {f: si[si_idx[f]] for f in heads}


def cross(a_files, b_files):
    A = np.array([E[f] for f in a_files])
    B = np.array([E[f] for f in b_files])
    return float((A @ B.T).mean())


anchor_of = {e['file'].replace('\\', '/'): p for p in PEOPLE
             for e in final['person'][p]['entries'] if e['file'].startswith(H4)}

# ---------- 标定：同人跨簇（用已确认簇 vs 该人分布在其他簇的已确认样本）----------
print('=== 同人跨簇（图像层）===')
same_vals = []
CONF = {1294: '清凝', 1346: '老君', 1153: '玄离'}
for cid, p in CONF.items():
    others = [e['file'].replace('\\', '/') for e in final['person'][p]['entries']
              if e['file'].startswith(H4) and e['file'] not in mem[cid]]
    if len(others) < 3:
        continue
    v = cross(mem[cid], others)
    same_vals.append(v)
    print('  簇%d(%s) ~ 该人其他已确认样本 %d 张：%.3f' % (cid, p, len(others), v))
print('  同人跨簇均值 %.3f' % np.mean(same_vals))

print('\n=== 异人跨簇（图像层）===')
diff_vals = []
for a, b in [(1294, 1346), (1294, 1153), (1346, 1153)]:
    v = cross(mem[a], mem[b])
    diff_vals.append(v)
    print('  簇%d ~ 簇%d：%.3f' % (a, b, v))
# 再补：三个已确认簇 vs 语义上明显不同人的簇（如灰色短发胡须簇 667）
for cid in (667, 537, 538):
    for c2 in (1294, 1346, 1153):
        v = cross(mem[cid], mem[c2])
        diff_vals.append(v)
print('  异人跨簇均值 %.3f（%d 对）' % (np.mean(diff_vals), len(diff_vals)))

lo, hi = np.mean(diff_vals), np.mean(same_vals)
print('\n两条带：异人 %.3f ／ 同人 %.3f（间隔 %.3f）' % (lo, hi, hi - lo))

# ---------- 相对口径分组 ----------
TH = (lo + hi) / 2
print('取中点 %.3f 作相对阈值' % TH)
unk = json.load(io.open('data/clusters/unknown_clusters.json', encoding='utf-8'))
unk = [c for c in unk if c['cluster'] not in (1294, 1346, 1153)]
unk.sort(key=lambda c: -c['n'])
ids = [c['cluster'] for c in unk]

pairs = []
for i in range(len(ids)):
    for j in range(i + 1, len(ids)):
        v = cross(mem[ids[i]], mem[ids[j]])
        if v >= TH:
            pairs.append((ids[i], ids[j], v))
parent = {i: i for i in ids}


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


for a, b, v in pairs:
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[ra] = rb
groups = defaultdict(list)
for i in ids:
    groups[find(i)].append(i)
gl = sorted(groups.values(), key=lambda g: -sum(len(mem[i]) for i in g))
print('\n未确认簇之间 >= %.3f 的簇对 %d 个 → 分成 %d 组'
      % (TH, len(pairs), len(gl)))
for gi, g in enumerate(gl, 1):
    tot = sum(len(mem[i]) for i in g)
    inner = ['%d~%d %.3f' % (a, b, v) for a, b, v in pairs if a in g and b in g]
    print('  组%d（%d 簇 / %d 张）：%s' % (gi, len(g), tot, sorted(g)))
    if inner:
        print('      组内：%s' % '、'.join(inner[:6]))

# ---------- 已确认簇与未确认簇的最近关系 ----------
print('\n=== 各未确认簇与四个人的「相对」最近关系 ===')
prof = {}
for p in PEOPLE:
    fs = [e['file'].replace('\\', '/') for e in final['person'][p]['entries']
          if e['file'].startswith(H4)]
    V = np.array([E[f] for f in fs])
    prof[p] = V
for cid in ids:
    vs = {p: float((np.array([E[f] for f in mem[cid]]) @ prof[p].T).max(axis=1).mean())
          for p in PEOPLE}
    best = max(vs, key=vs.get)
    print('  簇%-5d %3d 张 → 最近 %s（%.3f）  其余 %s'
          % (cid, len(mem[cid]), best, vs[best],
             {k: round(v, 3) for k, v in vs.items() if k != best}))

L = ['# 未确认簇的相似度分组（相对口径）\n',
     '**重要前提**：SigLIP 相似度在本库是**饱和**的 —— 不同人的簇质心也高达 '
     '0.945–0.958，簇内 0.945–0.960，全都挤在 0.85–0.98 这条窄带里。'
     '所以「相似度 ≥0.9 就是同一个人」这种**绝对阈值判断是错的**（我前面那版报告就错了）。'
     '只有**相对比较（谁更近）**有效 —— 这也解释了为什么四人 4 分类的留一准确率能到 92%。\n',
     '\n## 一、两条带（图像层跨簇平均相似度）\n',
     '\n| 关系 | 平均相似度 | 样本 |',
     '|---|---|---|',
     '| **异人跨簇** | %.3f | %d 对（已确认簇互比 + 与 667/537/538 比） |'
     % (lo, len(diff_vals)),
     '| **同人跨簇** | %.3f | %d 对（已确认簇 vs 该人散落在别处的样本） |'
     % (hi, len(same_vals)),
     '\n两条带只差 **%.3f** —— 极窄，所以自动分组只能当**提示**，不能当结论。\n'
     % (hi - lo),
     '\n## 二、按中点 %.3f 分出的组\n' % TH]
for gi, g in enumerate(gl, 1):
    tot = sum(len(mem[i]) for i in g)
    inner = ['%d~%d %.3f' % (a, b, v) for a, b, v in pairs if a in g and b in g]
    L.append('\n**第 %d 组**：%d 个簇 / %d 张 —— 簇 %s' % (gi, len(g), tot, sorted(g)))
    if inner:
        L.append('')
        L.append('  组内相似度：%s' % '、'.join(inner))
L.append('\n## 三、结论\n')
L.append('- **不要用绝对相似度判断同人**（本库饱和）；本报告的组也只是**提示**。')
L.append('- 相对关系里唯一稳定的一点：同一角色的不同簇，其逐图最近邻相似度会比'
         '异人簇高一点点（%.3f vs %.3f）—— 差距太小，单独依赖会出错。'
         % (hi, lo))
L.append('- 因此：**未确认簇仍然只能靠人眼看图**；本报告只是把你可能可以合并核对的'
         '簇放在一组，减少你的判断次数。')
io.open('chars/头图聚类/簇相似度分组.md', 'w', encoding='utf-8').write('\n'.join(L))
print('\n-> chars/头图聚类/簇相似度分组.md')

# ---------- 图：两条带 + 每个未确认簇到四人的相对差距 ----------
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
matplotlib.rcParams['axes.unicode_minus'] = False

fig, axes = plt.subplots(1, 2, figsize=(16, 6.2))
ax = axes[0]
rng = np.random.default_rng(0)
ax.scatter(diff_vals, rng.normal(1, .04, len(diff_vals)), s=60, color='#c0504d',
           label='异人跨簇（%d 对）' % len(diff_vals))
ax.scatter(same_vals, rng.normal(0, .04, len(same_vals)), s=90, color='#4a7ebb',
           marker='D', label='同人跨簇（%d 对）' % len(same_vals))
ax.set_yticks([0, 1])
ax.set_yticklabels(['同人', '异人'])
ax.set_xlabel('图像层跨簇平均相似度')
ax.set_title('两条带只差 %.3f —— 无法据此分组' % (hi - lo))
ax.grid(axis='x', alpha=.3)
ax.legend()

ax = axes[1]
gaps, labels = [], []
for cid in ids:
    vs = sorted((float((np.array([E[f] for f in mem[cid]]) @ prof[p].T).max(axis=1).mean())
                 for p in PEOPLE), reverse=True)
    gaps.append(vs[0] - vs[1])
    labels.append('%d(%d张)' % (cid, len(mem[cid])))
ax.bar(range(len(gaps)), gaps, color='#9bbb59')
ax.set_xticks(range(len(gaps)))
ax.set_xticklabels(labels, rotation=90, fontsize=7)
ax.set_ylabel('最近两人之间的相似度差')
ax.set_title('未确认簇：与四人的「第一名−第二名」差距（都 <0.03）')
ax.axhline(hi - lo, color='r', ls='--', label='同人/异人带间隔 %.3f' % (hi - lo))
ax.legend()
plt.tight_layout()
plt.savefig('chars/头图聚类/簇相似度矩阵.png', dpi=110)
print('-> chars/头图聚类/簇相似度矩阵.png')
