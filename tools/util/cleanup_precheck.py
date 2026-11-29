# -*- coding: utf-8 -*-
"""安全检查：被移动的脚本是否被"留下的脚本"import；tools/util 移动后还剩什么。"""
import glob
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
sys.argv = ['x', '--dry']
exec(io.open('tools/util/cleanup_repo.py', encoding='utf-8').read().split(
    '# ---------- 执行')[0])   # 只加载 moves 清单

moved = {os.path.basename(s)[:-3] for s, d, r in moves
         if s.endswith('.py') and 'tools/util' in s.replace('\\', '/')}
print('被移走的模块名 %d 个' % len(moved))

kept = [p for p in glob.glob('tools/util/*.py')
        if os.path.basename(p)[:-3] not in moved]
print('\n=== tools/util 移动后保留 %d 个 ===' % len(kept))
for p in sorted(kept):
    print('  %s' % os.path.basename(p))

print('\n=== 依赖检查：留下的脚本/管线脚本 import 了被移走的模块？===')
bad = []
for p in kept + glob.glob('tools/pipeline/*.py') + glob.glob('tools/*.py'):
    if os.path.basename(p)[:-3] in moved:
        continue
    s = io.open(p, encoding='utf-8', errors='replace').read()
    for m in moved:
        if re.search(r'\b(import|from)\s+%s\b' % re.escape(m), s):
            bad.append((p, m))
print('  %s' % (bad or '无（安全）'))

print('\n=== 检查：仍留在 tools/util 的脚本被哪些文档说明 ===')
docs = {}
for d in ['AGENTS.md', 'README.md', 'docs/REPO.md', 'docs/FINDINGS.md',
          'tools/scratch/README.md', 'chars/README.md']:
    if os.path.exists(d):
        docs[d] = io.open(d, encoding='utf-8').read()
for p in sorted(kept):
    b = os.path.basename(p)
    hit = [os.path.basename(k) for k, v in docs.items() if b in v]
    if not hit:
        print('  ⚠ 无文档说明：%s' % b)
print('  （上面列出的需要在 REPO.md 里补说明）')
