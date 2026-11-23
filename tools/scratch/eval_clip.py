# -*- coding: utf-8 -*-
"""评测 CLIP 嵌入 vs 文本描述：1-NN 身份准确率 + 聚类效果。

1-NN：对每个人 P 的每一张头，在全库找最近邻，看是否也属于 P。
"""
import io
import json
import os

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')

emb = np.load('data/tmp/emb_clipvitbasepatch32.npy')
files = json.load(open('data/tmp/emb_clipvitbasepatch32.json', encoding='utf-8'))
idx = {f: i for i, f in enumerate(files)}
print('嵌入 %s' % (emb.shape,))

# 每个人 → 文件集合
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))
final = {x['name']: x for x in json.load(open('data/final_persons.json', encoding='utf-8'))}

# 页面表
page_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        page_of.setdefault(h['file'], int(r['page']))

# ---- 1-NN 身份准确率（嵌入空间） ----
S = emb @ emb.T
np.fill_diagonal(S, -2.0)
nn = S.argmax(axis=1)

print('\n=== 1-NN 身份准确率（CLIP 图像嵌入）===')
for person, fs in pf.items():
    if len(fs) < 5:
        continue
    ids = [idx[f] for f in fs if f in idx]
    if not ids:
        continue
    hit = sum(1 for i in ids if files[nn[i]] in set(fs))
    print('  %-4s %3d 张，最近邻同属本人 %3d 张 → %.0f%%'
          % (person, len(ids), hit, 100.0 * hit / len(ids)))

# ---- 用已确认页做「该页的头是否互为最近邻」 ----
print('\n=== 各人物：已确认页上的头，最近邻是否也在同页 ===')
for person, fs in pf.items():
    if len(fs) < 5:
        continue
    fset = set(fs)
    ids = [idx[f] for f in fs if f in idx]
    same_page = sum(1 for i in ids if page_of.get(files[nn[i]]) == page_of.get(files[i]))
    same_person = sum(1 for i in ids if files[nn[i]] in fset)
    print('  %-4s 最近邻同人物 %.0f%%，同页 %.0f%%'
          % (person, 100.0 * same_person / len(ids), 100.0 * same_page / len(ids)))

# ---- 嵌入聚类：阈值扫描 ----
def cluster(thr):
    centers, members = [], []
    for i, f in enumerate(files):
        v = emb[i]
        best, bi = -2.0, -1
        for j, c in enumerate(centers):
            s = float(v @ c)
            if s > best:
                best, bi = s, j
        if best >= thr:
            members[bi].append(i)
            c = centers[bi] + v
            centers[bi] = c / np.linalg.norm(c)
        else:
            centers.append(v.copy())
            members.append([i])
    return members


covered = {page_of.get(f) for f in files}
print('\n=== 嵌入聚类（无同格互斥）===')
print('%-6s %6s %8s %s' % ('阈值', '簇数', '单成员', '人物 页精确率/召回率'))
for thr in (0.80, 0.85, 0.88, 0.90, 0.92):
    ms = cluster(thr)
    sizes = [len(m) for m in ms]
    parts = []
    for person, info in final.items():
        pages = set(info.get('pages', [])) & covered
        if not pages:
            continue
        best = max(ms, key=lambda m: len({page_of.get(files[i]) for i in m} & pages))
        cp = {page_of.get(files[i]) for i in best}
        inter = cp & pages
        parts.append('%s %.0f/%.0f' % (person[:2], 100 * len(inter) / max(1, len(cp)),
                                       100 * len(inter) / len(pages)))
    print('%-6.2f %6d %7.0f%%  %s' % (thr, len(ms),
                                     100.0 * sum(1 for s in sizes if s == 1) / len(ms),
                                     '  '.join(parts)))
