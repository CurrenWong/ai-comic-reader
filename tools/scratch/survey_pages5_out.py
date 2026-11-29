# -*- coding: utf-8 -*-
"""定位五页结果的真实产物：data/tmp 下的目录 + tools/pipeline 步骤脚本。"""
import json
import os

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

print('=== tools/ 一级 ===')
for d in sorted(os.listdir('tools')):
    p = os.path.join('tools', d)
    if os.path.isdir(p):
        print('   DIR  tools/%s  (%d 项)' % (d, len(os.listdir(p))))

if os.path.isdir('tools/pipeline'):
    print('\n=== tools/pipeline ===')
    for f in sorted(os.listdir('tools/pipeline')):
        print('   %8d B  %s' % (os.path.getsize(os.path.join('tools/pipeline', f)), f))

print('\n=== data/tmp 下的目录（按项数）===')
for d in sorted(os.listdir('data/tmp')):
    p = os.path.join('data/tmp', d)
    if os.path.isdir(p):
        fs = os.listdir(p)
        tot = sum(os.path.getsize(os.path.join(p, f)) for f in fs
                  if os.path.isfile(os.path.join(p, f)))
        print('   DIR  %-24s %3d 项  %.1f MB' % (d, len(fs), tot / 1048576))

print('\n=== data/tmp 根下的文件 ===')
for f in sorted(os.listdir('data/tmp')):
    p = os.path.join('data/tmp', f)
    if os.path.isfile(p):
        print('   %9d B  %s' % (os.path.getsize(p), f))
