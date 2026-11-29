# -*- coding: utf-8 -*-
"""列出候选文档大小 + data 目录下与五页相关的产物。"""
import os

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

FILES = ['docs/解读流水线.md', 'docs/PIPELINE.md', 'docs/P0试点报告_5页.md',
         'docs/五页解读流程测试_完整重跑.md', 'docs/五页解读流程测试.md',
         'docs/当前状态.md', 'docs/FINDINGS.md', 'docs/角色标注流程.md',
         'docs/五角色识别覆盖率.md', 'docs/P0五页头图墙核对清单.md']
print('=== 候选文档 ===')
for f in FILES:
    print('%8d B  %s' % (os.path.getsize(f) if os.path.exists(f) else -1, f))

print('\n=== data 顶层 ===')
for d in sorted(os.listdir('data')):
    p = os.path.join('data', d)
    if os.path.isdir(p):
        n = len(os.listdir(p))
        print('   DIR  %-28s %d 项' % (d, n))
    else:
        print('   FILE %-28s %d B' % (d, os.path.getsize(p)))

print('\n=== 与五页/pages5 相关的路径 ===')
for dp, dn, fn in os.walk('.'):
    dn[:] = [x for x in dn if x not in ('.git', '_trash', '__pycache__', 'node_modules')]
    for f in fn:
        low = f.lower()
        rel = os.path.relpath(os.path.join(dp, f), '.').replace('\\', '/')
        if ('pages5' in low or 'pages_5' in low) and not rel.startswith('tools/scratch'):
            print('   %8d B  %s' % (os.path.getsize(os.path.join(dp, f)), rel))
