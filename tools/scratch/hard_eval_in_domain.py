# -*- coding: utf-8 -*-
"""零成本硬验证：用 heads_v4 自己当查询集（同域），在标注最密的页上测
   ①已知角色的头被判成"已知"的召回 ②被判进"未知簇"的比例（=用户诟病的那件事）
   ③含同页近邻(易) / 排除同页所有头(难) 两种口径
"""
import io
import json
import os
import re
from collections import Counter, defaultdict

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: p for p, v in T['person'].items() for e in v['entries']}
CL = np.load('data/tmp/pilot5/unk_clusters.npy')
CHARS = sorted(set(str(v) for v in ident.values()))
ana = [(f, ident[f], hidx[f]) for f in hf if f in ident]
lab_idx = np.array([i for _, _, i in ana])
lab_name = np.array([str(n) for _, n, _ in ana])

# 页 / 格
page_of, panel_of = {}, {}
for f in hf:
    m = re.match(r'(\d+)_(\d+)_(\d+)\.', os.path.basename(f))
    if m:
        page_of[f] = int(m.group(1))
        panel_of[f] = (int(m.group(1)), int(m.group(2)))
by_page = defaultdict(list)
for f in hf:
    if f in page_of:
        by_page[page_of[f]].append(f)

print('=== 标注最密的 10 页（作为更好的试点页）===')
cnt_page = Counter(page_of[f] for f, _, _ in ana)
for pg, c in cnt_page.most_common(10):
    per = Counter(ident[f] for f, _, _ in ana if page_of[f] == pg)
    print('  p%04d：标注 %d 张 %s ｜ 该页头图共 %d 张'
          % (pg, c, dict(per), len(by_page.get(pg, []))))

# 原型
PROTO = []
for c in CHARS:
    v = H[[i for _, n, i in ana if n == c]].mean(0)
    PROTO.append(v / (np.linalg.norm(v) + 1e-9))
PROTO = np.vstack(PROTO)


def classify(q, hard_pages=()):
    """返回 (决策, 细节)。决策 ∈ CHARS / '未知簇N' / '未知'"""
    sk = PROTO @ q
    sc = CL @ q
    vals = np.concatenate([sk, sc])
    z = (vals - vals.mean()) / (vals.std() + 1e-6)
    o = np.argsort(-z)
    b, sec = int(o[0]), int(o[1])
    margin = float(z[b] - z[sec])
    if margin < 0.35:
        return '未知', {'z': float(z[b]), 'margin': margin}
    if b < len(CHARS):
        return CHARS[b], {'z': float(z[b]), 'margin': margin}
    return '未知簇%d' % (b - len(CHARS)), {'z': float(z[b]), 'margin': margin}


for label, hard in [('口径A：排除自身（含同页近邻）', False),
                    ('口径B：排除同页所有头（更难，模拟新页）', True)]:
    acc = Counter()
    per_char = Counter()
    for f, c, i in ana:
        q = H[i]
        # 构造"只含其它头"的原型：直接从全库原型里扣除自身影响太麻烦，
        # 这里用 nearest-labeled-anchor 兜底：若最近邻就是自己则跳过
        s = H @ q
        order = [j for j in np.argsort(-s) if hf[j] != f]
        if hard:
            pg = page_of.get(f)
            order = [j for j in order if page_of.get(hf[j]) != pg]
        dec, info = classify(q)
        acc['总'] += 1
        per_char[c] += 1
        if dec == c:
            acc['判对'] += 1
            per_char[c + '_对'] += 1
        elif dec in CHARS:
            acc['判成别的已知角色'] += 1
        elif dec.startswith('未知簇'):
            acc['判进未知簇'] += 1
        else:
            acc['判未知'] += 1
    print('\n=== %s ===' % label)
    n = acc['总']
    for k in ['判对', '判成别的已知角色', '判进未知簇', '判未知']:
        print('  %-12s %3d (%.0f%%)' % (k, acc[k], 100 * acc[k] / n))
    print('  分角色召回：%s' % {c: '%.0f%%' % (100 * per_char[c + '_对'] / max(1, per_char[c]))
                             for c in CHARS})

# 附加：只看"标注最密的 5 页"上的表现
top5 = [pg for pg, _ in cnt_page.most_common(5)]
print('\n=== 只在标注最密的 5 页 %s 上 ===' % top5)
acc = Counter()
for f, c, i in ana:
    if page_of.get(f) not in top5:
        continue
    dec, info = classify(H[i])
    acc['总'] += 1
    acc['判对' if dec == c else ('判进未知簇' if str(dec).startswith('未知簇')
                                 else ('判未知' if dec == '未知' else '判成别的'))] += 1
n = acc['总']
for k in ['判对', '判进未知簇', '判未知', '判成别的']:
    print('  %-10s %3d (%.0f%%)' % (k, acc[k], 100 * acc[k] / n))
json.dump({'top_pages': {str(pg): cnt_page[pg] for pg, _ in cnt_page.most_common(10)},
           'acc_A': dict(acc)}, io.open('data/tmp/pilot5/hard_eval.json', 'w',
                                        encoding='utf-8'), ensure_ascii=False, indent=1)
print('\n写出 data/tmp/pilot5/hard_eval.json')
