# -*- coding: utf-8 -*-
"""给 step20 加种子数量提示：少于 3 张时判定偏严（需全票通过）。"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = os.path.join(ROOT, 'tools', 'pipeline', 'step20_scan_named.py')

s = io.open(P, encoding='utf-8').read()
anchor = "    for s in seeds:\n"
i = s.find(anchor)
if i < 0:
    raise SystemExit('未找到插入点')

warn = """    if len(seeds) < 3:
        print('注意：只有 %d 张种子，判定要求全部同意（2 票制），会明显偏严；'
              '建议给 3 张以上、且尽量同一年龄段的头图' % len(seeds))
"""
if '判定要求全部同意' not in s:
    s = s[:i] + warn + s[i:]
    io.open(P, 'w', encoding='utf-8').write(s)
    print('已插入种子数量提示')
else:
    print('已存在，跳过')
