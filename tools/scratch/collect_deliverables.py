# -*- coding: utf-8 -*-
"""把本次交付物汇总到一个好找的文件夹（外发配额被封时的兜底：用户直接取文件）。"""
import io
import os
import shutil

ROOT = r'D:\Project\AI_comic_reader'
DST = os.path.join(ROOT, '交付_2026-11-27')
os.makedirs(DST, exist_ok=True)
items = [
    ('data/tmp/interp5c/五页解读_口径A全套.zip', '五页解读_口径A全套.zip（13文件：5张v2框版+5张p↔h对照+p957近景+报告）'),
    ('data/tmp/interp5c/p0718_p与h对照.jpg', 'p0718_p与h对照.jpg'),
    ('data/tmp/interp5c/p0875_解读框版v2.jpg', 'p0875_解读框版v2.jpg'),
    ('data/tmp/interp5c/p0957_解读框版v2.jpg', 'p0957_解读框版v2.jpg'),
    ('data/tmp/interp5c/p0048_解读框版v2.jpg', 'p0048_解读框版v2.jpg'),
    ('data/tmp/interp5c/p0236_解读框版v2.jpg', 'p0236_解读框版v2.jpg'),
    ('data/tmp/interp5c/p0957_下半_放大.jpg', 'p0957_下半_放大.jpg'),
    ('docs/png/解读流水线.png', '解读流水线.png（流水线正式版文档）'),
    ('docs/png/五页解读流程测试_完整重跑.png', '五页解读流程测试_完整重跑.png（解读报告）'),
    ('docs/解读流水线.md', '解读流水线.md'),
]
lines = ['# 本次交付（2026-11-27）\n',
         '外发媒体配额已封禁（图片发不出），文件都在本机，直接从这里取。\n']
for src, desc in items:
    s = os.path.join(ROOT, src.replace('/', os.sep))
    if not os.path.exists(s):
        lines.append('- %s —— **缺失**' % desc)
        continue
    d = os.path.join(DST, os.path.basename(src))
    shutil.copy2(s, d)
    lines.append('- `%s`（%.1f MB）—— %s' % (os.path.basename(src),
                                        os.path.getsize(d) / 1048576, desc))
io.open(os.path.join(DST, '_清单.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('交付目录：%s' % DST)
for f in sorted(os.listdir(DST)):
    print('  %-42s %8.2f MB' % (f, os.path.getsize(os.path.join(DST, f)) / 1048576))
try:
    os.remove(os.path.join(ROOT, 'data', 'tmp', '_quota_probe.png'))
except OSError:
    pass
