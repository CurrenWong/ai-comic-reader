# -*- coding: utf-8 -*-
"""汇总 doc_link_check 的死引用：按来源文件、按目标目录。"""
import io
import os
import re
import subprocess
from collections import Counter

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
r = subprocess.run([r'C:\Users\curre\.conda\envs\copaw\python.exe',
                    'tools/util/doc_link_check.py'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace')
lines = (r.stdout or '').splitlines()
src, tgt = Counter(), Counter()
samples = []
for l in lines:
    m = re.match(r'^\s*(\S+)\s*[-=]>\s*(\S+)', l)
    if m:
        src[m.group(1)] += 1
        t = m.group(2)
        parts = t.split('/')
        tgt['/'.join(parts[:2]) if len(parts) > 1 else parts[0]] += 1
        if len(samples) < 6:
            samples.append(l.strip())
print('按来源文件：')
for k, v in src.most_common(15):
    print('  %4d  %s' % (v, k))
print('\n按目标目录：')
for k, v in tgt.most_common(15):
    print('  %4d  %s' % (v, k))
print('\n样例：')
for s in samples:
    print('  ', s[:140])
