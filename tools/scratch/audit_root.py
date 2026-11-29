# -*- coding: utf-8 -*-
"""根目录清理勘查：README 现状、docs 列表、垃圾文件。"""
import io
import os

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
print('--- README.md (%d 字节) ---' % os.path.getsize('README.md'))
print(io.open('README.md', encoding='utf-8').read()[:2200])
print('\n--- docs/ ---')
for f in sorted(os.listdir('docs')):
    print('  %-28s %8d B' % (f, os.path.getsize(os.path.join('docs', f))))
print('\n--- 根目录可疑文件（名称含 % 或引号）---')
for f in os.listdir('.'):
    if '%' in f or '"' in f or "'" in f:
        print('  %r  %d B' % (f, os.path.getsize(f)))
print('\n--- 根目录全部条目 ---')
for f in sorted(os.listdir('.')):
    print('  %-30s %s' % (f, 'DIR' if os.path.isdir(f) else '%d B' % os.path.getsize(f)))
