# -*- coding: utf-8 -*-
"""构造带反例的评测基准：
   正样本 = 五人真值表锚点（235）
   硬负样本 = 「该格 VLM 具名全是非五人角色（无五人名）」的格内头框
               （标签噪声已记录：VLM 具名不一定对，但它标的是**其他主要角色**这一族）
"""
import io
import json
import os
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
FIVE = {'清凝', '老君', '无限', '玄离', '明王'}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
pos = {str(p): [e['file'] for e in v['entries']] for p, v in T['person'].items()}
pos_set = {f for v in pos.values() for f in v}

panel_names, panel_page = {}, {}
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    pg = None
    for part in str(r.get('file') or '').replace('\\', '/').split('/'):
        if part.startswith('p') and part[1:5].isdigit():
            pg = int(part[1:5])
    for pn in ((r.get('vlm') or {}).get('panels') or []):
        nm = {str(c.get('name')) for c in (pn.get('chars') or [])
              if c.get('name') and not str(c.get('name')).startswith('unknown')}
        if nm and pg is not None:
            panel_names[(pg, str(pn.get('id')))] = nm
            panel_page[(pg, str(pn.get('id')))] = pg

heads = defaultdict(list)
for l in io.open('data/heads_v4.jsonl', encoding='utf-8'):
    r = json.loads(l)
    for h in r.get('heads') or []:
        heads[(r['page'], str(r['panel']))].append(h['file'])

neg, neg_lab = [], []
for key, names in panel_names.items():
    if names & FIVE:                      # 该格出现五人的名字 → 不能当负样本
        continue
    for f in heads.get(key, []):
        if f in pos_set:                  # 已是正样本（不会发生，保险）
            continue
        neg.append(f)
        neg_lab.append('/'.join(sorted(names)))
print('正样本 %d 张（%s）' % (len(pos_set), {k: len(v) for k, v in pos.items()}))
print('硬负样本 %d 张，来自 %d 个格'
      % (len(neg), len({k for k in panel_names if not (panel_names[k] & FIVE)})))
print('\n负样本的名字组合 top15：')
for k, v in Counter(neg_lab).most_common(15):
    print('   %-22s %d 张' % (k, v))
print('\n负样本涉及的具名角色（按张数）：')
c2 = Counter()
for lab in neg_lab:
    for n in lab.split('/'):
        c2[n] += 1
for k, v in c2.most_common(15):
    print('   %-8s %d' % (k, v))

# 三模型嵌入是否齐
for m in ['siglipbasepatch16224', 'clipvitbasepatch32', 'dinov2small']:
    a = 'data/tmp/emb_%s.npy' % m
    b = 'data/tmp/emb_%s.json' % m
    ok = os.path.exists(a) and os.path.exists(b)
    n = len(json.load(io.open(b, encoding='utf-8'))) if ok else 0
    print('嵌入 %-22s %s（%d 条）' % (m, '✓' if ok else '✗', n))

json.dump({'pos': pos, 'neg': neg, 'neg_lab': neg_lab},
          io.open('data/tmp/bench_pools.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/bench_pools.json')
