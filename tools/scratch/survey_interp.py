# -*- coding: utf-8 -*-
"""看 tools/interp（解读流水线实现）与 data/tmp/interp5c（五页产物）。"""
import os

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

print('=== tools/interp ===')
for f in sorted(os.listdir('tools/interp')):
    p = os.path.join('tools/interp', f)
    print('   %8d B  %s' % (os.path.getsize(p) if os.path.isfile(p) else -1, f))

print('\n=== data/tmp/interp5c ===')
for f in sorted(os.listdir('data/tmp/interp5c')):
    p = os.path.join('data/tmp/interp5c', f)
    print('   %9d B  %s' % (os.path.getsize(p) if os.path.isfile(p) else -1, f))

print('\n=== data/tmp/interp5 ===')
for f in sorted(os.listdir('data/tmp/interp5')):
    p = os.path.join('data/tmp/interp5', f)
    print('   %9d B  %s' % (os.path.getsize(p) if os.path.isfile(p) else -1, f))

print('\n=== data/tmp/pilot5 顶层 ===')
fs = sorted(os.listdir('data/tmp/pilot5'))
print('   %d 项，前 30:' % len(fs))
for f in fs[:30]:
    p = os.path.join('data/tmp/pilot5', f)
    print('      %s%s' % (f, '' if os.path.isfile(p) else '/'))
