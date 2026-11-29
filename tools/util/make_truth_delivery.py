# -*- coding: utf-8 -*-
"""交付：把当前真值表（193 条）渲染成可发送的图片。
- 全表大图：chars/真值表.png（原始，可用于归档/客户）
- 交付图：1800px 宽 JPEG，按角色分段，单张控制在 ~900KB 以内
"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
t = json.load(io.open('data/truth_final.json', encoding='utf-8'))
im = Image.open('chars/真值表.png').convert('RGB')
print('原图 %s  %.2f MB' % (im.size, os.path.getsize('chars/真值表.png') / 1048576))

OUT = 'chars/新角色/真值表_193条_全表.jpg'
z = im.copy()
for w, q in [(1800, 90), (1600, 88), (1500, 86), (1400, 85)]:
    cand = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    cand.save(OUT, quality=q, optimize=True)
    kb = os.path.getsize(OUT) / 1024
    print('  试 %dpx q%d → %.0f KB' % (w, q, kb))
    if kb <= 780:
        z = cand
        break
else:
    z = cand
print('交付图 %s  %.0f KB' % (z.size, os.path.getsize(OUT) / 1024))

# 超长时再存一个"上半/下半"以便手机上看得清
if z.height > 3200:
    h = z.height // 2
    for i, box in enumerate([(0, 0, z.width, h), (0, h - 40, z.width, z.height)], 1):
        p = OUT.replace('.jpg', '_第%d段.jpg' % i)
        z.crop(box).save(p, quality=90, optimize=True)
        print('  分段%s %s  %.0f KB' % (i, os.path.getsize(p) / 1024,
                                      os.path.getsize(p) / 1024))
print('\n真值表当前：%s' % t['note'])
for p, v in t['person'].items():
    print('  %-4s %3d 张 / %2d 页' % (p, v['n'], v['page_count']))
print('  合计 %d 条' % t['total'])
