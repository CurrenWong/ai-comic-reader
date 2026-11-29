# -*- coding: utf-8 -*-
"""整理后体检：_trash 占用与分桶、关键资产、git 变更统计。"""
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)


def mb(p):
    t = 0
    for r, _, fs in os.walk(p):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(r, f))
            except Exception:
                pass
    return '%.1f MB' % (t / 1048576)


print('=== _trash/2026-11-25 分桶 ===')
base = '_trash/2026-11-25'
for d in sorted(os.listdir(base)):
    n = sum(len(fs) for _, _, fs in os.walk(os.path.join(base, d)))
    print('  %-20s %-10s %d 个文件' % (d, mb(os.path.join(base, d)), n))
print('  合计 %s' % mb('_trash'))

print('\n=== tools/scratch 现有脚本数 ===')
print('  %d 个 .py' % len([f for f in os.listdir('tools/scratch')
                          if f.endswith('.py')]))
print('  probe 子目录：%s' % os.listdir('tools/scratch/probe')
      if os.path.isdir('tools/scratch/probe') else '  无 probe 子目录')

print('\n=== git 状态汇总 ===')
r = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
lines = [x for x in r.stdout.splitlines() if x.strip()]
del_n = sum(1 for x in lines if x.startswith(' D') or x.startswith('D '))
ren_n = sum(1 for x in lines if x.startswith('R'))
oth = [x for x in lines if not (x.startswith(' D') or x.startswith('D ')
                                or x.startswith('R'))]
print('  删除/移动 %d 项，其它改动 %d 项' % (del_n, len(oth)))
for x in oth[:20]:
    print('    %s' % x)
