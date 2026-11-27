# -*- coding: utf-8 -*-
"""打包当前口径A的全部解读产物（不含任何口径A之前的旧图）。"""
import os
import zipfile

os.chdir(r'D:\Project\AI_comic_reader')
D = 'data/tmp/interp5c'
OUT = os.path.join(D, '五页解读_口径A全套.zip')
want = []
for f in sorted(os.listdir(D)):
    if not os.path.isfile(os.path.join(D, f)):
        continue
    if f.endswith('_解读框版v2.jpg'):          # 双图层框版（头框+人物框+连线）
        want.append(f)
    elif f.endswith('_解读框版.jpg'):          # 报告用框版（同口径A）
        want.append(f)
    elif f in ('p0957_下半_放大.jpg', 'p0718_p与h对照.jpg', 'p0957_p与h对照.jpg'):
        want.append(f)
want += [os.path.join('..', '..', 'docs', 'png', '五页解读流程测试_完整重跑.png'),
         os.path.join('..', '..', 'docs', '五页解读流程测试_完整重跑.md')]
z = zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED)
n = 0
for f in want:
    p = os.path.join(D, f) if not f.startswith('..') else os.path.normpath(os.path.join(D, f))
    if os.path.exists(p):
        z.write(p, os.path.basename(p))
        n += 1
    else:
        print('  缺: %s' % f)
z.close()
print('-> %s ｜ %d 个文件 ｜ %d KB' % (OUT, n, os.path.getsize(OUT) // 1024))
for i in zipfile.ZipFile(OUT).namelist():
    print('   ', i)
