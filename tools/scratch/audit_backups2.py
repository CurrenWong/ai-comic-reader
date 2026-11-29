# -*- coding: utf-8 -*-
"""找全 .bak 族文件（.bak / .bak2- / .bak_before_ / ~ / .orig / .old），区分跟踪状态。"""
import os
import re
import subprocess

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
BAK = re.compile(r'(\.bak\d*($|[._-])|~$|\.orig$|\.old$|\.save$|_before_|_backup\b)', re.I)
raw = subprocess.run(['git', 'ls-files', '-z'], stdout=subprocess.PIPE).stdout
tracked = set(f.decode('utf-8', 'replace') for f in raw.split(b'\0') if f)

rows = []
for dp, dn, fs in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in ('.git', '_trash', '__pycache__')]
    for f in fs:
        p = os.path.join(dp, f)
        rel = os.path.relpath(p, ROOT).replace('\\', '/')
        if BAK.search(rel) and not rel.endswith('.py'):
            rows.append((os.path.getsize(p), rel, rel in tracked))
print('共 %d 个（%.2f MB）' % (len(rows), sum(s for s, _, _ in rows) / 1048576))
print('\n--- 已跟踪（要从仓库和历史里去掉）---')
for s, rel, t in sorted(rows, reverse=True):
    if t:
        print('   %9.1f KB  %s' % (s / 1024, rel))
print('\n--- 未跟踪（本地磁盘，移到 _trash 可恢复）---')
for s, rel, t in sorted(rows, reverse=True):
    if not t:
        print('   %9.1f KB  %s' % (s / 1024, rel))
# 供后续脚本使用：输出跟踪路径清单
tlist = [rel for _, rel, t in rows if t]
open('data/tmp/_bak_tracked.txt', 'w', encoding='utf-8').write('\n'.join(tlist))
print('\n已把 %d 个跟踪路径写入 data/tmp/_bak_tracked.txt' % len(tlist))
