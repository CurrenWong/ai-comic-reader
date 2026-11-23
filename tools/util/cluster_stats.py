# -*- coding: utf-8 -*-
"""分族统计：把 3 张未显示的补进清凝，然后用新真值表给已有聚类打标签。

聚类本身用**原来的 44 个锚点**重算一次（输入不变 → 簇号与用户正在看的完全一致），
标签改用**扩充后的真值表**（121 条）统计每个簇里有多少已确认样本。

产物：chars/头图分族统计.md、chars/头图分族统计.png、
      data/clusters/cluster_stats.json
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist

matplotlib.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
matplotlib.rcParams['axes.unicode_minus'] = False

os.chdir(r'D:\Project\AI_comic_reader')
PEOPLE = ['清凝', '老君', '无限', '玄离']
H4 = 'chars/temp/heads_v4/'
D = 0.10

# ---------- 1. 补进 3 张 ----------
desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file'].replace('\\', '/')] = h.get('desc') or ''

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
added = 0
for e in final.get('pending_confirm', []):
    f = e['file']
    if f not in {x['file'] for x in final['person']['清凝']['entries']}:
        final['person']['清凝']['entries'].append(
            {'file': f, 'person': '清凝', 'page': int(os.path.basename(f)[:4]),
             'desc': desc_of.get(f, ''), 'source': '用户确认(簇1294未显示3张)',
             'confirmed_panel': True})
        added += 1
final['person']['清凝']['entries'].sort(key=lambda e: e['page'])
q = final['person']['清凝']
q['files'] = [e['file'] for e in q['entries']]
q['n'] = len(q['entries'])
q['pages'] = sorted({e['page'] for e in q['entries']})
q['page_count'] = len(q['pages'])
final['total'] = sum(final['person'][p]['n'] for p in PEOPLE)
final['pending_confirm'] = []
final['note'] = ('唯一真值表（只用 heads_v4 的 117 条 + 4 张上传参考图）：'
                 '清凝 %d / 老君 %d / 无限 %d / 玄离 %d = %d。'
                 % (q['n'], final['person']['老君']['n'], final['person']['无限']['n'],
                    final['person']['玄离']['n'], final['total']))
json.dump(final, io.open('data/truth_final.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('补进清凝 %d 张 → 清凝 %d 张，真值表共 %d 条' % (added, q['n'], final['total']))

# ---------- 2. 用原 44 锚点重算聚类（保证簇号不变） ----------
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

# 原 44 锚点 = 只能用最初那批来源（用户确认图 + 用户点名 heads_v4）。
# 之后各轮用户陆续确认的簇不能再进这里，否则聚类输入变化 → 簇号漂移。
ORIG_SRC = ('确认图(679ac59种子)', '用户点名(heads_v4)')
orig_anch, orig_tags = [], []
for p in PEOPLE:
    for e in final['person'][p]['entries']:
        f = e['file'].replace('\\', '/')
        if f.startswith(H4) and e['source'] in ORIG_SRC:
            orig_anch.append(f)
            orig_tags.append(p)
print('用于聚类的原锚点 %d 个' % len(orig_anch))

Z = np.vstack([np.array([si[si_idx[f]] for f in heads]),
               np.array([si[si_idx[f]] for f in orig_anch])])
lab = fcluster(linkage(pdist(Z, metric='cosine'), method='average'),
               t=D, criterion='distance')
mem = defaultdict(list)
for i, l in enumerate(lab[:len(heads)]):
    mem[l].append(heads[i])
print('聚类：%d 簇（原口径）' % len(mem))

# ---------- 3. 用新真值表给簇打标签 ----------
anchor_of = {e['file'].replace('\\', '/'): p for p in PEOPLE
             for e in final['person'][p]['entries']
             if e['file'].startswith(H4)}
tag = {}
for l, fs in mem.items():
    c = Counter(anchor_of[f] for f in fs if f in anchor_of)
    tag[l] = c

confirmed_cl = {p: [l for l in mem if tag[l].get(p)] for p in PEOPLE}
known_cl = {l for l in mem if tag[l]}
unk_cl = [l for l in mem if not tag[l]]
heads_known = sum(len(mem[l]) for l in known_cl)
heads_unk = sum(len(mem[l]) for l in unk_cl)

print('\n=== 分族统计 ===')
print('簇总数 %d，头图 %d 张' % (len(mem), len(heads)))
print('已被四人锚点覆盖的簇 %d 个（%.1f%% 的簇），含 %d 张头图（%.1f%%）'
      % (len(known_cl), len(known_cl) / len(mem) * 100, heads_known,
         heads_known / len(heads) * 100))
print('未确认的簇 %d 个，含 %d 张头图（%.1f%%）'
      % (len(unk_cl), heads_unk, heads_unk / len(heads) * 100))
for p in PEOPLE:
    ls = confirmed_cl[p]
    n = sum(len(mem[l]) for l in ls)
    print('  %-4s：%d 个簇，%d 张头图（占全库 %.1f%%）'
          % (p, len(ls), n, n / len(heads) * 100))

BUCK = [(1, 1, '1 张'), (2, 2, '2 张'), (3, 5, '3–5 张'), (6, 10, '6–10 张'),
        (11, 30, '11–30 张'), (31, 100, '31–100 张'), (101, 10**9, '100 张以上')]
print('\n%-12s %10s %10s %8s %8s' % ('簇规模', '簇数', '占比', '头图数', '占头图'))
dist = []
for lo, hi, name in BUCK:
    ls = [l for l in mem if lo <= len(mem[l]) <= hi]
    nh = sum(len(mem[l]) for l in ls)
    dist.append({'name': name, 'clusters': len(ls), 'heads': nh,
                 'known_clusters': sum(1 for l in ls if tag[l])})
    print('%-12s %10d %9.1f%% %8d %7.1f%%'
          % (name, len(ls), len(ls) / len(mem) * 100, nh, nh / len(heads) * 100))

top_unk = sorted(unk_cl, key=lambda l: -len(mem[l]))[:25]
ubig = [l for l in unk_cl if len(mem[l]) >= 11]
print('\n未确认簇 %d 个；其中 ≥11 张的 %d 个（%d 张头图）'
      % (len(unk_cl), len(ubig), sum(len(mem[l]) for l in ubig)))
print('最大的 25 个未确认簇：')
for l in top_unk[:15]:
    fs = sorted(mem[l])
    print('  簇%-6d %3d 张  起始 %s' % (l, len(fs), os.path.basename(fs[0])))

json.dump({'n_clusters': len(mem), 'n_heads': len(heads),
           'known_clusters': len(known_cl), 'unknown_clusters': len(unk_cl),
           'heads_in_known': heads_known, 'heads_in_unknown': heads_unk,
           'unknown_big_clusters': len(ubig),
           'unknown_big_heads': sum(len(mem[l]) for l in ubig),
           'per_person': {p: {'clusters': len(confirmed_cl[p]),
                              'heads': sum(len(mem[l]) for l in confirmed_cl[p])}
                          for p in PEOPLE},
           'distribution': dist,
           'top_unknown': [{'cluster': int(l), 'n': len(mem[l]),
                            'pages': sorted({int(os.path.basename(f)[:4])
                                             for f in mem[l]})}
                           for l in top_unk]},
          io.open('data/clusters/cluster_stats.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---------- 4. 图 ----------
fig, axes = plt.subplots(1, 3, figsize=(19, 5.2))
ax = axes[0]
names = [d['name'] for d in dist]
ax.bar(names, [d['clusters'] for d in dist], color='#4a7ebb')
ax.set_yscale('log')
ax.set_title('簇规模分布（簇数，对数轴）')
ax.set_ylabel('簇数')
for i, d in enumerate(dist):
    ax.text(i, d['clusters'] * 1.15, str(d['clusters']), ha='center', fontsize=9)
ax.tick_params(axis='x', rotation=20, labelsize=8)

ax = axes[1]
ax.bar(names, [d['heads'] for d in dist], color='#c0504d')
ax.set_yscale('log')
ax.set_title('每个规模段的头图数')
ax.set_ylabel('头图数')
for i, d in enumerate(dist):
    ax.text(i, d['heads'] * 1.15, str(d['heads']), ha='center', fontsize=9)
ax.tick_params(axis='x', rotation=20, labelsize=8)

ax = axes[2]
vals = [sum(len(mem[l]) for l in confirmed_cl[p]) for p in PEOPLE] + [heads_unk]
labs = PEOPLE + ['未确认']
cols = ['#4a7ebb', '#c0504d', '#9bbb59', '#8064a2', '#bbb']
ax.bar(labs, vals, color=cols)
ax.set_yscale('log')
ax.set_title('头图归属（按簇锚点；未确认 = 无任何四人锚点的簇）')
for i, v in enumerate(vals):
    ax.text(i, v * 1.15, str(v), ha='center', fontsize=10)
plt.tight_layout()
plt.savefig('chars/头图分族统计.png', dpi=110)
print('\n-> chars/头图分族统计.png')
