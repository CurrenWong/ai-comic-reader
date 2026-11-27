# -*- coding: utf-8 -*-
"""查 pages.vlm.jsonl：每页格数分布、vlm 字段结构、为什么只有小页号入选。"""
import io
import json
from collections import Counter, defaultdict

import os
os.chdir(r'D:\Project\AI_comic_reader')
pn_cnt = defaultdict(int)
keys = Counter()
n = 0
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    n += 1
    v = r.get('vlm')
    if isinstance(v, dict):
        keys[tuple(sorted(v.keys()))[:4]] += 1
    else:
        keys[('TYPE:' + type(v).__name__,)] += 1
    pg = None
    for part in str(r.get('file') or '').replace('\\', '/').split('/'):
        if part.startswith('p') and part[1:5].isdigit():
            pg = int(part[1:5])
    if pg is None:
        continue
    pn = (v or {}).get('panels') if isinstance(v, dict) else None
    pn_cnt[pg] += len(pn or [])
print('记录 %d ｜ 有格数的页 %d' % (n, len(pn_cnt)))
print('vlm 字段结构（前4键）分布：')
for k, c in keys.most_common(6):
    print('   %-60s %d' % (str(k)[:58], c))
vals = sorted(pn_cnt.values())
import statistics
if vals:
    print('每页格数：min %d ｜ p25 %d ｜ 中位 %d ｜ p75 %d ｜ max %d'
          % (vals[0], vals[len(vals) // 4], statistics.median(vals), vals[3 * len(vals) // 4],
             vals[-1]))
print('格数在 3-12 的页数 %d ｜ >12 的页数 %d ｜ <3 的页数 %d'
      % (sum(1 for v in vals if 3 <= v <= 12), sum(1 for v in vals if v > 12),
         sum(1 for v in vals if v < 3)))
print('抽样：p48 格数 %s ｜ p236 %s ｜ p718 %s ｜ p875 %s ｜ p957 %s ｜ p500 %s ｜ p900 %s'
      % (pn_cnt.get(48), pn_cnt.get(236), pn_cnt.get(718), pn_cnt.get(875), pn_cnt.get(957),
         pn_cnt.get(500), pn_cnt.get(900)))
# 5 页试点是哪些 file 名
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    if 'p0875' in str(r.get('file')) or 'p0957' in str(r.get('file')):
        print('样例记录 file=%s ｜ vlm 键=%s ｜ 格数=%d'
              % (r['file'], list((r.get('vlm') or {}).keys())[:6],
                 len((r.get('vlm') or {}).get('panels') or [])))
