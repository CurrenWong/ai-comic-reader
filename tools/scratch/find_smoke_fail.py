# -*- coding: utf-8 -*-
"""找出冒烟里失败的那一项。"""
import io

t = io.open('data/tmp/smoke2.log', encoding='utf-8', errors='replace').read().splitlines()
for i, l in enumerate(t):
    if ('✗' in l) or ('❌' in l) or ('FAIL' in l) or ('失败' in l and '结论' not in l):
        print('--- 命中行 %d ---' % (i + 1))
        print('\n'.join(t[max(0, i - 4):i + 8]))
        print()
