# -*- coding: utf-8 -*-
"""用 git ls-files -z 拿真实路径（不经 git 的引号转义），核对跟踪清单。"""
import io
import os
import subprocess
from collections import Counter

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
raw = subprocess.run(['git', 'ls-files', '-z'], capture_output=True).stdout
files = [f.decode('utf-8', 'replace') for f in raw.split(b'\0') if f]
print('跟踪文件总数:', len(files))
c = Counter()
for f in files:
    c[f.split('/')[0] if '/' in f else '(根)'] += 1
for k, v in c.most_common():
    print('  %-22s %d' % (k, v))

print('\n根目录跟踪项：')
for f in files:
    if '/' not in f:
        print('   %r' % f)

print('\ndocs/ 跟踪项：')
for f in sorted(f for f in files if f.startswith('docs/')):
    print('   %s' % f)

print('\n真正的垃圾（路径含 %s/引号/反斜杠）：')
bad = [f for f in files if '"' in f or '%' in f or '\\' in f]
for f in bad:
    print('   %r' % f)

print('\n根目录磁盘上的可疑文件：')
for f in sorted(os.listdir('.')):
    if '%' in f or '"' in f:
        print('   %r  %s' % (f, 'DIR' if os.path.isdir(f) else '%d B' % os.path.getsize(f)))

print('\n是否有非 ASCII 路径（确认只是转义显示问题）：')
non_ascii = [f for f in files if any(ord(ch) > 127 for ch in f)]
print('   %d / %d 个跟踪文件含非 ASCII 字符（正常，中文章节/文档名）' % (len(non_ascii), len(files)))
