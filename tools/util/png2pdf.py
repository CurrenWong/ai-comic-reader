# -*- coding: utf-8 -*-
"""把 md2png 产出的分页 PNG 合成一份 PDF（单链接交付用）。"""
import io
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
src = sys.argv[1] if len(sys.argv) > 1 else 'data/tmp/interp5c/png'
out = sys.argv[2] if len(sys.argv) > 2 else 'data/tmp/interp5c/五页解读_完整版.pdf'
files = sorted(os.path.join(src, f) for f in os.listdir(src) if f.endswith('.png'))
ims = []
for f in files:
    im = Image.open(f).convert('RGB')
    ims.append(im)
    print('  +', os.path.basename(f), im.size)
if not ims:
    raise SystemExit('没有 PNG')
ims[0].save(out, save_all=True, append_images=ims[1:], resolution=150.0, quality=88)
print('输出 %s（%d 页，%.1f MB）' % (out, len(ims), os.path.getsize(out) / 1048576))
