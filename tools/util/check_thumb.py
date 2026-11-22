# -*- coding: utf-8 -*-
import io
import json
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

import sys
sys.path.insert(0, os.path.join(ROOT, 'tools', 'util'))
import build_viewer as bv

for rel in ('chars/heads/p0033_2_7.jpg', 'chars/heads/p0146_5_2.jpg'):
    im = Image.open(rel).convert('RGB')
    box = bv.content_box(im)
    g = im.crop(box).convert('L')
    px = list(g.resize((40, 40)).getdata())
    black = 100.0 * sum(1 for v in px if v < 18) / len(px)
    print(rel, 'size', im.size, 'box', box, '裁后黑 %.0f%%' % black)
    t = bv.thumb(rel)
    ti = Image.open(os.path.join('chars', t)).convert('RGB')
    gp = list(ti.convert('L').resize((40, 40)).getdata())
    print('   缩略图', t, ti.size, '黑 %.0f%%' % (100.0 * sum(1 for v in gp if v < 18) / len(gp)))
