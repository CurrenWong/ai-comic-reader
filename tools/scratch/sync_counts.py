# -*- coding: utf-8 -*-
"""把文档里的脚本计数统一为 27（tools/util 实际数量）。"""
import io
import os

os.chdir(r'D:\Project\AI_comic_reader')
n = len([f for f in os.listdir('tools/util') if f.endswith('.py')])
print('tools/util 实际 %d 个' % n)
for p in ['docs/REPO.md', 'AGENTS.md', 'chars/README.md', 'tools/scratch/README.md']:
    s = io.open(p, encoding='utf-8').read()
    for old in ['22 个', '24 个', '25 个']:
        s = s.replace(old, '%d 个' % n)
    io.open(p, 'w', encoding='utf-8').write(s)
    print('  %s 已同步' % p)
for p in ['docs/REPO.md', 'AGENTS.md']:
    s = io.open(p, encoding='utf-8').read()
    for line in s.splitlines():
        if '%d 个' % n in line and ('当前在用' in line or 'tools/util' in line):
            print('  %s: %s' % (p, line.strip()[:110]))
