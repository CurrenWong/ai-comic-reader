# -*- coding: utf-8 -*-
"""诊断：谁还在命中 *.bak*。列出所有 ref 与匹配的提交/路径。"""
import subprocess


def g(*a):
    r = subprocess.run(['git'] + list(a), capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    return r.stdout.strip()


print('=== 所有 ref ===')
print(g('for-each-ref', '--format=%(refname) %(objectname:short) %(committerdate:short)'))

print('\n=== --all 命中 *.bak* 的提交 ===')
out = g('log', '--all', '--oneline', '--name-status', '--', '*.bak*')
print(out[:2000] if out else '（无）')

print('\n=== 只看 main 分支 ===')
out = g('log', 'main', '--oneline', '--name-status', '--', '*.bak*')
print(out[:1200] if out else '（main 无命中 ✅）')

print('\n=== 全历史任何提交里出现过的 .bak 精确路径 ===')
out = g('log', '--all', '--pretty=format:', '--name-only', '--diff-filter=A', '--', '*.bak*')
paths = sorted({l for l in out.splitlines() if l.strip()})
for p in paths:
    print('   ', p)

print('\n=== main 里现存含 "bak" 的文件 ===')
print(g('ls-files', '*bak*') or '（无）')

print('\n=== 悬空对象检查（旧历史是否还在倉库）===')
print(g('count-objects', '-vH'))
