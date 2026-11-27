# -*- coding: utf-8 -*-
"""把 media/ 下已用不上的大文件移出（挪到仓库 _trash/，可恢复），为外发腾配额。"""
import os
import shutil

src_dir = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\_trash_outbound\2026-11-27'
dst_dir = r'D:\Project\AI_comic_reader\_trash\2026-11-27\outbound_media'
os.makedirs(dst_dir, exist_ok=True)
for f in os.listdir(src_dir):
    s = os.path.join(src_dir, f)
    d = os.path.join(dst_dir, f)
    if os.path.exists(d):
        os.remove(d)
    shutil.move(s, d)
    print('  移出 media/ → %s (%8.2f MB)' % (d, os.path.getsize(d) / 1048576))
try:
    os.rmdir(src_dir)
    os.rmdir(os.path.dirname(src_dir))
except OSError:
    pass


def size_of(p):
    t = 0
    for dp, _, fs in os.walk(p):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return t


print('media/ 现有占用 %.1f MB' % (size_of(r'C:\Users\curre\.copaw\workspaces\J6c4mu\media') / 1048576))
