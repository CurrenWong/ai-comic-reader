# -*- coding: utf-8 -*-
"""统计外发暂存区占用（排查发送配额超限）。"""
import os

root = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\outbound'
tot = 0
files = []
for dp, _, fs in os.walk(root):
    for f in fs:
        fp = os.path.join(dp, f)
        try:
            sz = os.path.getsize(fp)
        except OSError:
            continue
        tot += sz
        files.append((sz, os.path.relpath(fp, root)))
print('外发暂存区：%d 个文件，共 %.1f MB' % (len(files), tot / 1048576))
for sz, n in sorted(files, reverse=True)[:20]:
    print('  %8.2f MB  %s' % (sz / 1048576, n))
