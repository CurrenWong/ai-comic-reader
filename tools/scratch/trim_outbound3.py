# -*- coding: utf-8 -*-
"""清理外发暂存区：把已作废的旧交付物挪到仓库 _trash/（可恢复），保留当次最新交付。"""
import os
import shutil

OUT = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\outbound'
DST = r'D:\Project\AI_comic_reader\_trash\2026-11-27\outbound_media\outbound'
os.makedirs(DST, exist_ok=True)
KEEP = {'五页解读_口径A全套.zip', '解读流水线.png', 'p0718_p与h对照.jpg',
        'p0875_解读框版v2.jpg', 'p0957_解读框版v2.jpg', 'p0957_p与h对照.jpg',
        'p0718_解读框版v2.jpg'}


def size_of(p):
    t = 0
    for dp, _, fs in os.walk(p):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return t


moved = freed = 0
for d in sorted(os.listdir(OUT)):
    dp = os.path.join(OUT, d)
    if not os.path.isdir(dp):
        continue
    for dp2, _, fs in os.walk(dp):
        for f in fs:
            if f in KEEP:
                continue
            src = os.path.join(dp2, f)
            dst = os.path.join(DST, '%s_%s' % (d[:8], f))
            try:
                sz = os.path.getsize(src)
                if os.path.exists(dst):
                    os.remove(dst)
                shutil.move(src, dst)
                moved += 1
                freed += sz
            except OSError as e:
                print('  跳过 %s（%s）' % (f, e))
print('挪走 %d 个旧交付物，腾出 %.1f MB → %s' % (moved, freed / 1048576, DST))
print('outbound 现占用 %.1f MB' % (size_of(OUT) / 1048576))
