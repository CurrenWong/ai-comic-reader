# -*- coding: utf-8 -*-
"""新旧头框的宽高比分布：判断有多少「头」其实是整个人。"""
import io
import json

os_dir = r'D:\Project\AI_comic_reader'

for tag, p in (('旧', os_dir + r'\data\heads.jsonl'),
               ('新', os_dir + r'\data\tmp\heads_new.jsonl')):
    ar = []
    for line in io.open(p, encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            w, hh = h['size']
            ar.append(max(w, hh) / max(1, min(w, hh)))
    ar.sort()
    n = len(ar)
    print('%s：%d 个头，宽高比中位 %.2f，>1.5 的 %d 个（%.0f%%），>2 的 %d 个'
          % (tag, n, ar[n // 2], sum(1 for a in ar if a > 1.5),
             100.0 * sum(1 for a in ar if a > 1.5) / n,
             sum(1 for a in ar if a > 2)))
