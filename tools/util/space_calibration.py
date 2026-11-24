# -*- coding: utf-8 -*-
"""标定：哪个特征空间里"同一人"的相似度真正高、异人真正低？

用你已确认的四人样本算：同人平均相似度 vs 异人平均相似度 → 差距最大的空间
才是能用来找"铁核心"的空间。（聚类失败是因为空间/阈值不对，不是不能分）
"""
import io
import json
import os

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}

e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
Xb = np.array([e[idx[h]] for h in heads])
Xe = np.load('data/tmp/emb_eva02_r224.npy')
ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
eidx = {k: i for i, k in enumerate(ef)}
Xe = np.array([Xe[eidx[h]] for h in heads])
norm = lambda A: A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
SPACES = {'SigLIP-B': norm(Xb), 'EVA02': norm(Xe),
          '融合': np.hstack([norm(Xb), norm(Xe)])}
# 融合空间两段都归一化 → 相似度上限 2，除以 2 归一化到 1
SPACES['融合/2'] = SPACES['融合'] / 2

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[os.path.basename(en['file'].replace('\\', '/'))] = p
lab = {p: [hidx[k] for k in who if who[k] == p and k in hidx] for p in PEOPLE}

print('%-10s %8s %8s %8s %8s %8s %8s' % ('空间', '同人中位', '同人p05', '异人中位',
                                          '异人p95', '差距', '同人配对'))
out = {}
for nm, X in SPACES.items():
    same_all, diff_all = [], []
    for p in PEOPLE:
        I = lab[p]
        S = X[I] @ X[I].T
        iu = np.triu_indices(len(I), 1)
        same_all += list(S[iu])
    for a in range(len(PEOPLE)):
        for b in range(a + 1, len(PEOPLE)):
            S = X[lab[PEOPLE[a]]] @ X[lab[PEOPLE[b]]].T
            diff_all += list(S.ravel())
    same = np.array(same_all)
    diff = np.array(diff_all)
    gap = float(np.median(same) - np.median(diff))
    print('%-10s %8.3f %8.3f %8.3f %8.3f %8.3f %8d'
          % (nm, np.median(same), np.percentile(same, 5), np.median(diff),
             np.percentile(diff, 95), gap, len(same)))
    out[nm] = {'same_med': float(np.median(same)), 'same_p05': float(np.percentile(same, 5)),
               'diff_med': float(np.median(diff)),
               'diff_p95': float(np.percentile(diff, 95)), 'gap': gap}
best = max(out.items(), key=lambda kv: kv[1]['gap'])
print('\n→ 差距最大：%s（%.3f）。理想情况：同人 p05 明显高于异人 p95' % (best[0], best[1]['gap']))
print('  同人 p05 %.3f vs 异人 p95 %.3f → %s'
      % (best[1]['same_p05'], best[1]['diff_p95'],
         '可以分' if best[1]['same_p05'] > best[1]['diff_p95'] else '两者重叠（说明单人内部差异大）'))
json.dump(out, io.open('data/tmp/space_calib.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
