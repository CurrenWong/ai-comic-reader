# -*- coding: utf-8 -*-
"""把报告 PNG/MD 复制进输出目录后重新打包（避免相对路径丢失），并校验压缩包内容。"""
import os
import shutil
import zipfile

os.chdir(r'D:\Project\AI_comic_reader')
D = 'data/tmp/interp5c'
shutil.copy2('docs/png/五页解读流程测试_完整重跑.png', D)
shutil.copy2('docs/五页解读流程测试_完整重跑.md', D)
OUT = os.path.join(D, '五页解读_口径A全套.zip')
names = []
for f in sorted(os.listdir(D)):
    if not os.path.isfile(os.path.join(D, f)):
        continue
    if (f.endswith('_解读框版v2.jpg') or f.endswith('_解读框版.jpg')
            or f in ('p0957_下半_放大.jpg', 'p0718_p与h对照.jpg', 'p0957_p与h对照.jpg',
                     '五页解读流程测试_完整重跑.png', '五页解读流程测试_完整重跑.md')):
        names.append(f)
z = zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED)
for f in names:
    z.write(os.path.join(D, f), f)
z.close()
print('-> %s ｜ %d 个文件 ｜ %d KB' % (OUT, len(names), os.path.getsize(OUT) // 1024))
for f in names:
    print('   %-44s %6d KB' % (f, os.path.getsize(os.path.join(D, f)) // 1024))
