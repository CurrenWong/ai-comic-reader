# -*- coding: utf-8 -*-
"""把 media/ 下体积大的用户上传源文件移到仓库 src/（原书的正确位置，只读不改），
   为外发媒体腾配额。移动而非删除，并留清单，随时可移回。"""
import io
import os
import shutil

MEDIA = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media'
DST = r'D:\Project\AI_comic_reader\src\_uploads_2026-11-27'
os.makedirs(DST, exist_ok=True)
MIN = 20 * 1024 * 1024
moved = []
for f in sorted(os.listdir(MEDIA)):
    p = os.path.join(MEDIA, f)
    if not os.path.isfile(p):
        continue
    sz = os.path.getsize(p)
    if sz < MIN:
        continue
    d = os.path.join(DST, f)
    if os.path.exists(d):
        os.remove(d)
    shutil.move(p, d)
    moved.append((f, sz))
    print('  移出 %8.1f MB  %s' % (sz / 1048576, f))
with io.open(os.path.join(DST, '_清单.md'), 'w', encoding='utf-8') as fh:
    fh.write('# 2026-11-27 从 media/ 移出的用户上传文件\n\n'
             '原因：media/ 占用触发外发媒体配额上限（"Outbound media storage quota exceeded"），\n'
             '导致图片发不出去。文件**移出而非删除**，随时可移回 `media/`。\n\n')
    for f, sz in moved:
        fh.write('- `%s`（%.1f MB）\n' % (f, sz / 1048576))


def size_of(p):
    t = 0
    for dp, _, fs in os.walk(p):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return t


print('\nmedia/ 现占用 %.1f MB（移走 %.1f MB）' % (size_of(MEDIA) / 1048576,
                                          sum(s for _, s in moved) / 1048576))
print('新位置：%s' % DST)
