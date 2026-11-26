# -*- coding: utf-8 -*-
"""第一步：摸清可做「反例」的素材 —— VLM 具名的非五人角色，有多少能落到单头格上。"""
import io
import json
import os
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
FIVE = {'清凝', '老君', '无限', '玄离', '明王'}

cnt = Counter()
panel_named = defaultdict(set)          # (page,panel) → {名字}
shape = None
n_rec = n_pan = 0
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    n_rec += 1
    pg = None
    for part in str(r.get('file') or '').replace('\\', '/').split('/'):
        if part.startswith('p') and part[1:5].isdigit():
            pg = int(part[1:5])
    for pn in ((r.get('vlm') or {}).get('panels') or []):
        n_pan += 1
        for c in (pn.get('chars') or []):
            if shape is None:
                shape = c
            nm = str(c.get('name') or '')
            if nm and not nm.startswith('unknown'):
                cnt[nm] += 1
                if pg is not None:
                    panel_named[(pg, str(pn.get('id')))].add(nm)
print('页记录 %d ｜ 面板 %d' % (n_rec, n_pan))
print('chars 字段：%s' % (list(shape) if shape else None))
print('样例：%s' % json.dumps(shape, ensure_ascii=False)[:260])
print('\n具名角色 top20：')
for k, v in cnt.most_common(20):
    print('   %-8s %d' % (k, v))
print('具名种类 %d ｜ 具名条目 %d' % (len(cnt), sum(cnt.values())))

# 头记录：每格有几个头
heads = defaultdict(list)
for l in io.open('data/heads_v4.jsonl', encoding='utf-8'):
    r = json.loads(l)
    for h in r.get('heads') or []:
        heads[(r['page'], str(r['panel']))].append(h)

# 负样本候选：该格恰好 1 个头 + VLM 恰好叫出 1 个非五人名字
neg = defaultdict(list)
for key, names in panel_named.items():
    nf = names - FIVE
    if len(names) == 1 and len(nf) == 1 and len(heads.get(key, [])) == 1:
        neg[list(nf)[0]].append(heads[key][0]['file'])
print('\n=== 可做反例的稳定样本（单头格 + VLM 单位具名）===')
for k, v in sorted(neg.items(), key=lambda t: -len(t[1]))[:18]:
    print('   %-8s %3d 张' % (k, len(v)))
print('合计 %d 张 / %d 个角色' % (sum(len(v) for v in neg.values()), len(neg)))
json.dump({k: v for k, v in neg.items()}, io.open('data/tmp/neg_pools.json', 'w',
                                                 encoding='utf-8'), ensure_ascii=False, indent=1)
print('-> data/tmp/neg_pools.json')
