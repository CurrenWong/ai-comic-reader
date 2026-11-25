# -*- coding: utf-8 -*-
"""查看两个会写回真值表的脚本的相关片段。"""
import io

for p, lo, hi in [('tools/util/verify_siglip.py', 78, 92),
                  ('tools/util/cluster_stats.py', 48, 68)]:
    s = io.open(p, encoding='utf-8').read().splitlines()
    print('==== %s 第 %d-%d 行' % (p, lo, hi))
    for i in range(lo - 1, min(hi, len(s))):
        print('%d: %s' % (i + 1, s[i]))
    print()
