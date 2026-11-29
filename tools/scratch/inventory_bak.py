# -*- coding: utf-8 -*-
"""盘点 .bak 类文件：跟踪/未跟踪、体积、分布。"""
import os
import re
import subprocess
from collections import Counter

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
BAK = re.compile(r'(\.bak($|[._-])|~$|\.orig$|\.old$|\.tmp\.|_bak_?)', re.I)

raw = subprocess.run(['git', 'ls-files', '-z'], stdout=subprocess.PIPE).stdout
tracked = set(f.decode('utf-8', 'replace') for f in raw.split(b'\0') if f)

print('=== 被跟踪的 .bak 类文件 ===')
tb = []
for f in sorted(tracked):
    if BAK.search(f):
        p = os.path.join(ROOT, f.replace('/', os.sep))
        s = os.path.getsize(p) if os.path.exists(p) else -1
        tb.append((s, f))
for s, f in sorted(tb, reverse=True):
    print('   %8.1f KB  %s' % (s / 1024, f))
print('   合计 %d 个 / %.2f MB' % (len(tb), sum(s for s, _ in tb if s > 0) / 1048576))

print('\n=== 磁盘上（含未跟踪，排除 .git/_trash）的 .bak 类文件 ===')
disk = []
for dp, dn, fs in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in ('.git', '_trash', '__pycache__')]
    for f in fs:
        if BAK.search(f):
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, ROOT).replace('\\', '/')
            disk.append((os.path.getsize(p), rel, rel in tracked))
by_dir = Counter()
for s, rel, t in disk:
    by_dir['/'.join(rel.split('/')[:2]) if '/' in rel else '(根)'] += 1
print('   合计 %d 个 / %.2f MB' % (len(disk), sum(s for s, _, _ in disk) / 1048576))
for k, v in by_dir.most_common(12):
    print('   %-34s %d 个' % (k, v))
print('\n   明细（前 25 个，按体积）：')
for s, rel, t in sorted(disk, reverse=True)[:25]:
    print('   %8.1f KB  %-58s %s' % (s / 1024, rel, '已跟踪' if t else '未跟踪'))
