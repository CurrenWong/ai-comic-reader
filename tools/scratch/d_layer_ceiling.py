# -*- coding: utf-8 -*-
"""零成本测量：D 层「格内人物 crop → SigLIP 检索 → 身份」在已有锚点上的上限。
方法：233 条已命名锚点做留一 —— 把每条锚点当"未知人物"，在【其余已命名锚点】里检索最近邻，
      看最近邻的身份是否等于它自己的身份。这正是 D 层上线后的行为模拟。
"""
import io
import json
import os
import sys
import types
import importlib.machinery
from collections import Counter, defaultdict

if 'torchaudio' not in sys.modules:
    try:
        import torchaudio  # noqa
    except Exception:
        _m = types.ModuleType('torchaudio')
        _m.__spec__ = importlib.machinery.ModuleSpec('torchaudio', None)
        _m.__version__ = '2.6.0'
        sys.modules['torchaudio'] = _m

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy')
hidx = {f: i for i, f in enumerate(hf)}

anchors = []           # (文件, 角色, 向量索引)
for p, v in T['person'].items():
    for e in v['entries']:
        if e['file'] in hidx:
            anchors.append((e['file'], p, hidx[e['file']]))
print('已命名锚点（heads_v4 内）：%d 条' % len(anchors))
byc = defaultdict(list)
for f, p, i in anchors:
    byc[p].append(i)

res = {}
for scope, label in [(set(), '留一：候选池=其余全部已命名锚点'),
                     (None, '留一：候选池=已命名锚点(同角色也允许)＋全库3414最近邻')]:
    pass

# ---- 试验1：纯留一（只用已命名锚点做候选池）----
def run(cand_pool_fn, name):
    ok = 0
    tot = 0
    per = defaultdict(lambda: [0, 0])
    conf = Counter()
    for f, p, i in anchors:
        pool = cand_pool_fn(p, i)
        if not pool:
            continue
        s = H[i] @ H[pool].T
        j = int(np.argmax(s))
        pred = anchors[pool[j]][1]
        tot += 1
        per[p][1] += 1
        if pred == p:
            ok += 1
            per[p][0] += 1
            conf[round(float(s[j]), 1)] += 1
    print('\n=== %s ===' % name)
    print('  总体：%d/%d = %.1f%%' % (ok, tot, 100 * ok / max(1, tot)))
    for p, (a, b) in per.items():
        print('    %-4s %2d/%-2d = %.0f%%' % (p, a, b, 100 * a / max(1, b)))
    return ok / max(1, tot), {p: a / max(1, b) for p, (a, b) in per.items()}


acc_pure, per_pure = run(
    lambda p, i: [k for k, (_, pp, _) in enumerate(anchors) if pp == p or True
                  if k != i], '试验1：只用已命名锚点做候选池（严格留一）')

# ---- 试验2：两跳（模拟自我强化：先在全库找最近邻，若未命名，再用它的"标签"）----
# 全库最近邻 → 若该头图已命名 → 直接用其身份；否则看它的最近命名锚点（传播）
def run2():
    ok = tot = 0
    per = defaultdict(lambda: [0, 0])
    for f, p, i in anchors:
        s = H[i] @ H.T
        order = np.argsort(-s)
        top = order[0]
        if top == i:
            top = order[1]
        nnf = hf[top]
        # 该最近邻的身份：直接标注，或传播（它的最近命名锚点）
        lab = None
        for f2, p2, i2 in anchors:
            if f2 == nnf:
                lab = p2
                break
        if lab is None:
            s2 = H[top] @ H[[i2 for (_, _, i2) in anchors]].T
            j = int(np.argmax(s2))
            lab = anchors[j][1]
        tot += 1
        per[p][1] += 1
        if lab == p:
            ok += 1
            per[p][0] += 1
    print('\n=== 试验2：全库最近邻 + 标签传播（模拟自我强化后）===')
    print('  总体：%d/%d = %.1f%%' % (ok, tot, 100 * ok / max(1, tot)))
    for p, (a, b) in per.items():
        print('    %-4s %2d/%-2d = %.0f%%' % (p, a, b, 100 * a / max(1, b)))
    return ok / max(1, tot), {p: a / max(1, b) for p, (a, b) in per.items()}


acc_prop, per_prop = run2()

json.dump({'pure_leave_one_out': {'overall': acc_pure, 'per_char': per_pure},
           'full_nn_with_propagation': {'overall': acc_prop, 'per_char': per_prop}},
          io.open('data/tmp/d_layer_ceiling.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n写出 data/tmp/d_layer_ceiling.json')
