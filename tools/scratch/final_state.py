# -*- coding: utf-8 -*-
"""收尾：删临时提交信息文件、打印最终状态。"""
import io
import os
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')
if os.path.exists('_c3.txt'):
    os.remove('_c3.txt')
    print('已删除临时文件 _c3.txt')

t = 0
for r, _, fs in os.walk('_trash'):
    for f in fs:
        try:
            t += os.path.getsize(os.path.join(r, f))
        except Exception:
            pass
print('\n_trash 合计 %.1f MB' % (t / 1048576))
for d in sorted(os.listdir('_trash/2026-11-25')):
    s = 0
    for r, _, fs in os.walk(os.path.join('_trash/2026-11-25', d)):
        for f in fs:
            try:
                s += os.path.getsize(os.path.join(r, f))
            except Exception:
                pass
    print('  %-16s %8.1f MB' % (d, s / 1048576))

print('\n顶层剩余：')
for e in sorted(os.listdir('.')):
    if e in ('.git',):
        continue
    print('  %-14s %s' % (e, '目录' if os.path.isdir(e) else '%.0f KB'
                          % (os.path.getsize(e) / 1024)))

r = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
print('\ngit 状态：%s' % ('干净' if not [x for x in r.stdout.splitlines() if x.strip()]
                        else r.stdout))
r2 = subprocess.run(['git', 'log', '--oneline', '-3'], capture_output=True, text=True)
print('最近提交：\n%s' % r2.stdout.strip())
