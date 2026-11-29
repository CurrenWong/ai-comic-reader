# -*- coding: utf-8 -*-
"""枚举**全部历史**中出现过的 .bak 类路径（含已被删除/改名的旧路径）。"""
import re
import subprocess

r = subprocess.run(['git', 'log', '--all', '--pretty=format:', '--name-only'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace')
paths = [l.strip().strip('"') for l in r.stdout.splitlines() if l.strip()]
PAT = re.compile(r'(\.bak|~$|\.orig$|\.old$)', re.I)
bak = sorted({p for p in paths if PAT.search(p)})
print('历史中出现过的 bak 类路径：%d 个' % len(bak))
for p in bak:
    print('   %s' % p)

print('\n判定：这些路径里，哪些是"文件名真的以 bak 结尾/带 bak 后缀"的分支路径？')
bases = sorted({p.split('/')[-1] for p in bak})
print('   文件名集合：')
for b in bases:
    print('     %s' % b)

print('\n=== filter-repo 支持的路径过滤参数 ===')
h = subprocess.run(['git', 'filter-repo', '--help'], capture_output=True, text=True,
                   encoding='utf-8', errors='replace').stdout
for line in h.splitlines():
    if 'path' in line.lower() and line.strip().startswith('-'):
        print('   %s' % line.strip()[:110])
