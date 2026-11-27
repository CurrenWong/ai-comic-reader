# -*- coding: utf-8 -*-
"""外发暂存区瘦身：把早期无关的大文件（视频等）挪到 media/_trash_outbound/（可恢复，不删除）。"""
import os
import shutil

root = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\outbound'
trash = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\_trash_outbound\2026-11-27'
os.makedirs(trash, exist_ok=True)
moved = 0
freed = 0
for dp, _, fs in os.walk(root):
    for f in fs:
        fp = os.path.join(dp, f)
        try:
            sz = os.path.getsize(fp)
        except OSError:
            continue
        if sz < 5 * 1024 * 1024:          # 只挪大文件（>5MB）
            continue
        if f.lower().endswith(('.mp4', '.mov', '.avi', '.mkv')):
            dst = os.path.join(trash, f)
            shutil.move(fp, dst)
            moved += 1
            freed += sz
            print('  挪出 %8.2f MB  %s' % (sz / 1048576, f))
print('共挪出 %d 个文件，腾出 %.1f MB（原文件在 %s，可随时移回）'
      % (moved, freed / 1048576, trash))


def size_of(p):
    t = 0
    for dp, _, fs in os.walk(p):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return t


print('现在 outbound 占用 %.1f MB' % (size_of(root) / 1048576))
