# -*- coding: utf-8 -*-
"""最终方案：原型判定 + 标签证据 + 矛盾优先人眼。

1. 原型最近邻给判定（96.2% / margin≥0.04 99.3%）
2. Danbooru 标签给"看得见的理由"（额带/眼色/发色…）
3. 两者矛盾 → 优先给人眼看（最省时间的顺序）
4. 产出带证据的标注表（可直接抽查）
"""
import io
import json
import os
from collections import Counter

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']

heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
proto = json.load(io.open('data/tmp/prototypes.json', encoding='utf-8'))
SIM = np.load('data/tmp/proto_sim.npy')

# ---- 原型判定（自匹配已剔除的相似度在 detect_new_characters 里算过，这里重算一致版） ----
e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
Xe = np.load('data/tmp/emb_eva02_r224.npy')
ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
eidx = {k: i for i, k in enumerate(ef)}
norm = lambda A: A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
X = np.hstack([norm(np.array([e[idx[h]] for h in heads])),
               norm(np.array([Xe[eidx[h]] for h in heads]))])
PP = {p: [hidx[x] for x in proto['prototypes'][p]] for p in PEOPLE}
SIM2 = np.zeros((len(heads), 4))
for c, p in enumerate(PEOPLE):
    for gi in range(len(heads)):
        cand = [q for q in PP[p] if q != gi] or PP[p]
        SIM2[gi, c] = float(np.max(X[gi] @ X[cand].T))
order = np.argsort(-SIM2, axis=1)
top1 = np.array([PEOPLE[i] for i in order[:, 0]])
top2 = np.array([PEOPLE[i] for i in order[:, 1]])
margin = SIM2[np.arange(len(heads)), order[:, 0]] - SIM2[np.arange(len(heads)), order[:, 1]]

# ---- 标签证据 ----
rule = json.load(io.open('data/tmp/rule_model.json', encoding='utf-8'))
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    tag_ids.append(r.split(',')[1])
tidx = {t: i for i, t in enumerate(tag_ids)}
EV_TAGS = ['headband', 'purple_eyes', 'yellow_eyes', 'green_eyes', 'blue_eyes',
           'brown_eyes', 'red_eyes', 'grey_eyes', 'black_hair', 'brown_hair',
           'short_hair', 'long_hair', 'fangs', 'hair_ribbon', 'hair_bow', 'beard',
           'mustache', 'pointed_ears', 'animal_ears', 'earring', 'ponytail']
EV_TAGS = [t for t in EV_TAGS if t in tidx]
ev_cols = np.array([tidx[t] for t in EV_TAGS])

# 每人最具判别力的标签（用已确认样本的中位数差）
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
who = {}
for p in PEOPLE:
    for en in final['person'][p]['entries']:
        who[os.path.basename(en['file'].replace('\\', '/'))] = p
lab_idx = np.array([hidx[f] for f in who if f in hidx])
lab_y = np.array([who[os.path.basename(heads[i])] for i in lab_idx])
per_tags = {}
for c, p in enumerate(PEOPLE):
    sel = [i for i, gi in enumerate(lab_idx) if lab_y[i] == p]
    meds = []
    for j in ev_cols:
        v = P[lab_idx[sel], j]
        meds.append((tag_ids[j], float(np.median(v))))
    meds.sort(key=lambda z: -z[1])
    per_tags[p] = meds[:4]
print('=== 每人最突出的标签证据（已确认样本中位数） ===')
for p in PEOPLE:
    print('  %s: %s' % (p, '  '.join('%s %.2f' % (t, v) for t, v in per_tags[p])))

# ---- 证据 + 判定表 ----
def evidence(gi, p):
    """某人被判为 p 时，最支持它的几个标签（该标签后验 / 全库中位数比）。"""
    out = []
    for t, _ in per_tags[p]:
        j = tidx[t]
        v = float(P[gi, j])
        base = float(np.median(P[:, j]))
        out.append((t, v, v - base))
    out.sort(key=lambda z: -(z[1] - z[2]))
    return out[:3]

rows = []
for gi in range(len(heads)):
    fn = os.path.basename(heads[gi])
    p = top1[gi]
    ev = evidence(gi, p)
    rows.append({'file': fn, 'label': p, 'label2': top2[gi],
                 'margin': round(float(margin[gi]), 4),
                 'maxsim': round(float(SIM2[gi].max()), 4),
                 'confirmed': who.get(fn),
                 'evidence': '; '.join('%s=%.2f' % (t, v) for t, v, _ in ev)})
json.dump(rows, io.open('data/tmp/labeled_with_evidence.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---- 一致性：原型 vs 用户已确认 ----
ok = sum(1 for r in rows if r['confirmed'] and r['label'] == r['confirmed'])
tot = sum(1 for r in rows if r['confirmed'])
hi = [r for r in rows if r['confirmed'] and r['margin'] >= 0.04]
print('\n=== 全库判定 vs 用户已确认（%d 张） ===' % tot)
print('  全部一致率 %.1f%%（%d/%d）' % (ok / tot * 100, ok, tot))
print('  margin≥0.04 的 %d 张里一致率 %.1f%%'
      % (len(hi), sum(1 for r in hi if r['label'] == r['confirmed']) / len(hi) * 100))
# 矛盾清单
conf = [r for r in rows if r['confirmed'] and r['label'] != r['confirmed']]
print('  矛盾 %d 张：' % len(conf))
for r in sorted(conf, key=lambda z: -z['margin'])[:10]:
    print('     %s 真值=%s 判=%s margin=%.3f 证据 %s'
          % (r['file'], r['confirmed'], r['label'], r['margin'], r['evidence']))

# ---- 三档工作量 ----
direct = [r for r in rows if r['margin'] >= 0.04]
amb = [r for r in rows if r['margin'] < 0.04]
print('\n=== 工作量分档 ===')
print('  直给 %d 张（margin≥0.04）' % len(direct))
print('  待人眼 %d 张（margin<0.04）' % len(amb))
cnt = Counter(r['label'] for r in amb)
print('  待人眼的判定分布: %s' % dict(cnt))
json.dump({'direct': len(direct), 'ambiguous': len(amb),
           'amb_by_label': dict(cnt),
           'label_dist': dict(Counter(r['label'] for r in rows))},
          io.open('data/tmp/workload.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
