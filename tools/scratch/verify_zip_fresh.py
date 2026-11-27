# -*- coding: utf-8 -*-
"""核对 zip 里装的图确实是磁盘上最新的（逐文件 CRC 比对）。"""
import io
import os
import zipfile
import zlib

os.chdir(r'D:\Project\AI_comic_reader')
D = 'data/tmp/interp5c'
z = zipfile.ZipFile(os.path.join(D, '五页解读_口径A全套.zip'))
same = diff = 0
for i in z.infolist():
    p = os.path.join(D, i.filename)
    if not os.path.exists(p):
        p = os.path.join('docs/png', i.filename) if i.filename.endswith('.png') else \
            os.path.join('docs', i.filename)
    if not os.path.exists(p):
        print('  ? 找不到对应磁盘文件: %s' % i.filename)
        continue
    crc = zlib.crc32(io.open(p, 'rb').read())
    if crc == i.CRC:
        same += 1
    else:
        diff += 1
        print('  ⚠ 不一致（zip 里是旧版）: %s' % i.filename)
print('逐文件 CRC：与磁盘一致 %d 个，不一致 %d 个 → %s'
      % (same, diff, 'zip 就是最新' if diff == 0 else 'zip 需要重打'))
