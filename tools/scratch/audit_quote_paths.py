# -*- coding: utf-8 -*-
"""查清"带引号前缀"的跟踪文件是什么，与正常路径是否重复。"""
import io
import os
import subprocess

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
out = subprocess.run(['git', 'ls-files'], capture_output=True, text=True,
                     encoding='utf-8', errors='replace').stdout
files = [x for x in out.splitlines() if x.strip()]
bad = [f for f in files if f.startswith('"')]
print('带引号前缀的跟踪文件：%d 个' % len(bad))
for f in bad[:30]:
    print('   ', repr(f))
print('\n对照：磁盘上是否同时存在正常路径版本？')
for f in bad[:12]:
    clean = f.lstrip('"')
    print('   %-46s 正常版存在: %s' % (clean[:46], os.path.exists(clean)))
print('\n对照：磁盘 chapters/ 目录实况')
for dp, dn, fn in os.walk('chapters'):
    print('   ', dp, len(fn), '个文件')
    for x in fn[:4]:
        print('      ', x)
    break
print('\n磁盘上的"引号开头"路径（根级）：')
for f in sorted(os.listdir('.')):
    if f.startswith('"'):
        print('   %r  %s' % (f, 'DIR' if os.path.isdir(f) else os.path.getsize(f)))
print('\nchapters/ 下是否真有引号目录：')
for f in sorted(os.listdir('.')):
    if f.startswith('"') and os.path.isdir(f):
        print('   %r → %d 个文件' % (f, sum(len(fs) for _, _, fs in os.walk(f))))
