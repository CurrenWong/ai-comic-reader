# -*- coding: utf-8 -*-
"""列出 media/ 下各子目录占用，找出还在吃配额的大头。"""
import os

root = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media'


def size_of(p):
    t = 0
    n = 0
    for dp, _, fs in os.walk(p):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(dp, f))
                n += 1
            except OSError:
                pass
    return t, n


tot, tn = size_of(root)
print('media/ 合计 %.1f MB / %d 文件' % (tot / 1048576, tn))
for d in sorted(os.listdir(root)):
    p = os.path.join(root, d)
    if os.path.isdir(p):
        t, n = size_of(p)
        print('  %-14s %8.1f MB  %4d 文件' % (d, t / 1048576, n))
    else:
        print('  %-14s %8.1f MB (单文件)' % (d, os.path.getsize(p) / 1048576))
