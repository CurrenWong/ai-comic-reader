# -*- coding: utf-8 -*-
"""基于 SigLIP 的头图聚类。

两步：
  A. 有种子分配：用唯一真值表的 44 张 heads_v4 锚点算四人类中心，
     把全部 3414 张头图分给最近的类中心，给相似度分层（阈值由锚点自身的
     留一相似度分布标定），并用 CLIP 的类中心做第二意见。
  B. 无监督聚类：对全部头图做余弦层次聚类，按锚点标注簇，
     找出「成员多但无锚点」的簇 = 潜在未登记角色。

产物：
  data/clusters/head_siglip_assign.csv   每张头图的分配与分层
  data/clusters/head_clusters.json       无监督簇摘要
  chars/头图聚类/                        人工核对用拼图
  chars/头图SigLIP聚类.md                报告
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
OUT = 'chars/头图聚类'
os.makedirs(OUT, exist_ok=True)
os.makedirs('data/clusters', exist_ok=True)

# ---------- 载入嵌入 ----------
def load(tag):
    e = np.load('data/tmp/emb_%s.npy' % tag)
    f = [x.replace('\\', '/') for x in json.load(io.open('data/tmp/emb_%s.json' % tag,
                                                        encoding='utf-8'))]
    ex = 'data/tmp/emb_extra_%s.npy' % tag
    if os.path.exists(ex):
        e = np.vstack([e, np.load(ex)])
        f = f + [x.replace('\\', '/') for x in
                 json.load(io.open(ex.replace('.npy', '.json'), encoding='utf-8'))]
    e = e / np.linalg.norm(e, axis=1, keepdims=True)
    return {k: i for i, k in enumerate(f)}, e


si_idx, si = load('siglipbasepatch16224')
cl_idx, cl = load('clipvitbasepatch32')

heads = sorted(H4 + os.path.basename(p)
               for p in os.listdir(H4) if p.endswith('.jpg'))
print('头图 %d 张' % len(heads))

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
anch = defaultdict(list)   # 人 → [文件]
refs = defaultdict(list)
for p in PEOPLE:
    for e in final['person'][p]['entries']:
        f = e['file'].replace('\\', '/')
        (anch if f.startswith(H4) else refs)[p].append(f)

H = np.array([si[si_idx[f]] for f in heads])          # 头图 SigLIP
C = np.array([cl[cl_idx[f]] for f in heads])          # 头图 CLIP
cent, ccent = {}, {}
for p in PEOPLE:
    A = np.array([si[si_idx[f]] for f in anch[p]])
    cent[p] = A.mean(axis=0) / np.linalg.norm(A.mean(axis=0))
    B = np.array([cl[cl_idx[f]] for f in anch[p]])
    ccent[p] = B.mean(axis=0) / np.linalg.norm(B.mean(axis=0))
print('锚点：%s' % {p: len(anch[p]) for p in PEOPLE})

# ---------- 阈值标定：锚点对自身类中心的留一相似度 ----------
calib = {}
for p in PEOPLE:
    A = np.array([si[si_idx[f]] for f in anch[p]])
    n = len(A)
    s = A @ A.T
    np.fill_diagonal(s, np.nan)
    loo = np.nanmean(s, axis=1)           # 该锚点与其他同人样本的平均相似度
    calib[p] = {'n': n, 'median': float(np.median(loo)),
                'p25': float(np.percentile(loo, 25)),
                'min': float(loo.min())}
    print('  %-4s 锚点自身同人平均相似度 中位 %.3f  p25 %.3f  最低 %.3f'
          % (p, calib[p]['median'], calib[p]['p25'], calib[p]['min']))
T_HIGH = float(np.median([calib[p]['median'] for p in PEOPLE]))   # 典型同人相似度
T_LOW = float(np.percentile([calib[p]['p25'] for p in PEOPLE], 25))
print('标定：高置信阈值 %.3f，低置信阈值 %.3f' % (T_HIGH, T_LOW))

# ---------- A. 分配 ----------
rows = []
for i, f in enumerate(heads):
    ss = {p: float(H[i] @ cent[p]) for p in PEOPLE}
    cs = {p: float(C[i] @ ccent[p]) for p in PEOPLE}
    sp = max(ss, key=ss.get)
    cp = max(cs, key=cs.get)
    v = ss[sp]
    if v >= T_HIGH and cp == sp:
        tier = 'A 高置信'
    elif v >= T_HIGH:
        tier = 'B 单模型高'
    elif v >= T_LOW:
        tier = 'C 存疑'
    else:
        tier = 'D 不像四人'
    rows.append({'file': f, 'siglip': sp, 'sim': round(v, 4),
                 'clip': cp, 'csim': round(cs[cp], 4), 'tier': tier,
                 'page': int(os.path.basename(f)[:4])})

cnt = Counter((r['siglip'], r['tier']) for r in rows)
print('\n分配结果（行=人，列=层）：')
print('%-6s %9s %9s %9s %9s %9s' % ('', 'A 高置信', 'B 单模型高', 'C 存疑',
                                    'D 不像四人', '合计'))
for p in PEOPLE:
    vs = [cnt[(p, t)] for t in ['A 高置信', 'B 单模型高', 'C 存疑', 'D 不像四人']]
    print('%-6s %9d %9d %9d %9d %9d' % (p, *vs, sum(vs)))
print('%-6s %9d' % ('合计', len(rows)))

import csv
with io.open('data/clusters/head_siglip_assign.csv', 'w', encoding='utf-8-sig',
             newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=['file', 'page', 'siglip', 'sim', 'clip',
                                       'csim', 'tier'])
    w.writeheader()
    w.writerows(sorted(rows, key=lambda r: -r['sim']))
print('-> data/clusters/head_siglip_assign.csv')

# ---------- 拼图 ----------
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
except Exception:
    font = ImageFont.load_default()
CELL, COLS = 150, 12


def sheet(files, labels, path, title, rows_max=6):
    """出拼图；超过一页上限时自动分页（文件名加 _pN），标题标注 N/M 张。

    教训：早期版本静默截断到 12×6=72 张，导致用户只看到 75 张簇的前 72 张。
    """
    per = COLS * rows_max
    root, ext = os.path.splitext(path)
    n_pages = max(1, (len(files) + per - 1) // per)
    for pi in range(n_pages):
        fs = files[pi * per:(pi + 1) * per]
        ls = labels[pi * per:(pi + 1) * per]
        if not fs:
            continue
        p = path if n_pages == 1 else '%s_p%d%s' % (root, pi + 1, ext)
        t = title if n_pages == 1 else '%s（第 %d/%d 页，第 %d–%d 张，共 %d 张）' % (
            title, pi + 1, n_pages, pi * per + 1, pi * per + len(fs), len(files))
        rows_n = (len(fs) + COLS - 1) // COLS
        im = Image.new('RGB', (COLS * CELL, rows_n * (CELL + 18) + 26),
                       (255, 255, 255))
        d = ImageDraw.Draw(im)
        d.text((6, 5), t, fill=(150, 0, 0), font=font)
        for k, f in enumerate(fs):
            im_ = Image.open(f).convert('RGB')
            im_.thumbnail((CELL - 6, CELL - 6))
            x, y = (k % COLS) * CELL, 26 + (k // COLS) * (CELL + 18)
            im.paste(im_, (x + 3, y + 2))
            d.text((x + 3, y + CELL - 2), ls[k], fill=(90, 90, 90), font=font)
        im.save(p, quality=92)
        print('-> %s (%d 张)' % (p, len(fs)))


anchor_set = {f for p in PEOPLE for f in anch[p]}
for p in PEOPLE:
    sel = [r for r in rows if r['siglip'] == p and r['file'] not in anchor_set]
    sel.sort(key=lambda r: -r['sim'])
    tierA = [r for r in sel if r['tier'].startswith('A')]
    sheet([r['file'] for r in sel], ['%s %.2f' % (os.path.basename(r['file'])[:9], r['sim'])
                                     for r in sel],
          os.path.join(OUT, '%s_最像72.jpg' % p),
          '%s：SigLIP 类中心最像的 72 张（共 %d 张归入，其中 A 层 %d 张）'
          % (p, len(sel), len(tierA)))

json.dump({'calib': calib, 'T_HIGH': T_HIGH, 'T_LOW': T_LOW,
           'counts': {('%s|%s' % k): v for k, v in cnt.items()}},
          io.open('data/clusters/assign_summary.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---------- B. 无监督聚类（相似度 0.90 = 距离 0.10，实测无一簇跨人） ----------
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist

Z = np.vstack([H, np.array([si[si_idx[f]] for p in PEOPLE for f in anch[p]])])
D = 0.10          # 余弦距离阈值 → 相似度 0.90
print('计算 %d 个样本的平均连接层次聚类 ...' % len(Z), flush=True)
Zl = linkage(pdist(Z, metric='cosine'), method='average')
lab = fcluster(Zl, t=D, criterion='distance')
print('无监督聚类（余弦距离 %.2f，相似度 %.2f）：%d 簇' % (D, 1 - D, lab.max()))

anchor_tags = [p for p in PEOPLE for f in anch[p]]
cl_members, cl_tags = defaultdict(list), defaultdict(Counter)
for i, l in enumerate(lab[:len(heads)]):
    cl_members[l].append(heads[i])
for i, l in enumerate(lab[len(heads):]):
    cl_tags[l][anchor_tags[i]] += 1

mixed = [l for l in cl_members if len(cl_tags[l]) > 1]
print('跨人簇 %d 个：%s' % (len(mixed), mixed[:5]))

# 每人：所有含其人锚点的簇的成员并集 = 高精度候选池
assign_of = {r['file']: r['siglip'] for r in rows}
prio = {'A 高置信': 3, 'B 单模型高': 2, 'C 存疑': 1, 'D 不像四人': 0}
pool_stat = {}
for p in PEOPLE:
    ls = [l for l in cl_members if cl_tags[l].get(p)]
    pool = [f for l in ls for f in cl_members[l]]
    agree = sum(1 for f in pool if assign_of.get(f) == p)
    pool.sort(key=lambda f: (os.path.basename(f)[:4]))
    pool_stat[p] = {'clusters': len(ls), 'pool': len(pool), 'agree': agree,
                    'agree_rate': round(agree / max(1, len(pool)), 3)}
    print('  %-4s 含锚点簇 %3d 个 → 候选池 %4d 张（其中 Part A 也判为%s的 %4d 张 = %.0f%%）'
          % (p, len(ls), len(pool), p, agree, agree / max(1, len(pool)) * 100))
    sel = sorted(pool, key=lambda f: -[r['sim'] for r in rows
                                       if r['file'] == f][0])
    sheet(sel, ['%s' % os.path.basename(f)[:9] for f in sel],
          os.path.join(OUT, '%s_纯簇池.jpg' % p),
          '%s：SigLIP 相似度 0.90 纯簇候选池（%d 张，含锚点簇 %d 个）'
          % (p, len(pool), len(ls)), rows_max=6)

# 无锚点的簇 = 潜在未登记角色
unknown = sorted((l for l in cl_members if not cl_tags[l]),
                 key=lambda l: -len(cl_members[l]))
print('\n无锚点簇 %d 个，最大的 10 个：' % len(unknown))
for l in unknown[:10]:
    print('  簇%-6d %4d 张  例：%s' % (l, len(cl_members[l]),
                                     os.path.basename(cl_members[l][0])[:9]))
for k, l in enumerate(unknown[:8]):
    fs = sorted(cl_members[l])
    sheet(fs, ['%s' % os.path.basename(f)[:9] for f in fs],
          os.path.join(OUT, '未知角色_%02d_%d张.jpg' % (k + 1, len(fs))),
          '无锚点簇：%d 张（潜在未登记角色，需人眼确认）' % len(fs))

json.dump({'distance_threshold': D, 'n_clusters': int(lab.max()),
           'mixed_clusters': [int(l) for l in mixed],
           'pools': pool_stat,
           'clusters': [{'cluster': int(l), 'n': len(cl_members[l]),
                         'anchor': dict(cl_tags[l])} for l in cl_members]},
          io.open('data/clusters/head_clusters.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('-> data/clusters/head_clusters.json')
