# -*- coding: utf-8 -*-
"""按前缀统计跟踪文件，并检查 docs 里的文档是否都被跟踪。"""
import io
import os
import subprocess
from collections import Counter

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
out = subprocess.run(['git', 'ls-files'], capture_output=True, text=True,
                     encoding='utf-8', errors='replace').stdout
files = [x for x in out.splitlines() if x.strip()]
print('跟踪文件总数:', len(files))
c = Counter()
for f in files:
    c[f.split('/')[0] if '/' in f else '(根)'] += 1
for k, v in c.most_common():
    print('  %-14s %d' % (k, v))
print('\ndocs 下磁盘文件 vs 跟踪状态：')
tracked = set(files)
for f in sorted(os.listdir('docs')):
    p = 'docs/' + f
    print('  %-34s %s' % (f, '已跟踪' if p in tracked else ('目录' if os.path.isdir(os.path.join('docs', f)) else '未跟踪')))
print('\n未跟踪的 docs 文件：')
for f in sorted(os.listdir('docs')):
    p = 'docs/' + f
    if os.path.isfile(os.path.join('docs', f)) and p not in tracked:
        print('  ', p, os.path.getsize(os.path.join('docs', f)))
