# -*- coding: utf-8 -*-
"""真值表轻量交付：
 1) 整表压缩 JPEG（质量 88，控制体积）
 2) 按角色拆 5 张 PNG（微软雅黑渲染，列：序号/文件/页/描述/来源）
 3) 打包 zip
"""
import io
import json
import os
import zipfile

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
OUT = 'chars/真值表_分角色'
os.makedirs(OUT, exist_ok=True)


def font(sz, bold=False):
    cands = [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
             r'C:\Windows\Fonts\simhei.ttf', r'C:\Windows\Fonts\simsun.ttc']
    for c in cands:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, sz)
            except Exception:
                pass
    return ImageFont.load_default()


f_hd = font(30, True)
f_cell = font(24)
f_sm = font(20)
COLS = [('序号', 90), ('文件', 430), ('页', 110), ('描述', 720), ('来源', 560)]
W = sum(c[1] for c in COLS) + 40
paths = []

for person, v in T['person'].items():
    rows = v['entries']
    rh = 42
    H = 110 + rh * (len(rows) + 1)
    im = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(im)
    d.text((20, 22), '真值表 · %s（%d 条 / %d 页）' % (person, v['n'], v['page_count']),
           font=f_hd, fill='black')
    d.text((20, 62), '唯一真值表 data/truth_final.json · 生成于 2026-11-25 · 权威来源，勿手改',
           font=f_sm, fill='#666')
    x = 20
    for name, w in COLS:
        d.rectangle([x, 100, x + w - 6, 100 + rh], fill='#eef1f5')
        d.text((x + 8, 108), name, font=f_hd, fill='black')
        x += w
    y = 100 + rh
    for i, e in enumerate(rows, 1):
        vals = [str(i), os.path.basename(e['file']), str(e.get('page', '')),
                (e.get('desc') or '')[:34], (e.get('source') or '')[:26]]
        x = 20
        for (name, w), val in zip(COLS, vals):
            if i % 2 == 0:
                d.rectangle([x, y, x + w - 6, y + rh], fill='#fafbfc')
            d.text((x + 8, y + 9), val, font=f_cell, fill='#222')
            x += w
        y += rh
    p = os.path.join(OUT, '%s.png' % person)
    im.save(p, optimize=True)
    paths.append(p)
    print('%s.png  %dx%d  %d KB  (%d 条)' % (person, im.size[0], im.size[1],
          os.path.getsize(p) // 1024, len(rows)))

# 整表压缩 JPEG
src = 'chars/真值表.png'
dst = 'chars/真值表.jpg'
im = Image.open(src).convert('RGB')
im.save(dst, quality=88, optimize=True)
print('\n整表 JPEG：%s %dx%d %d KB（原 PNG %d KB）'
      % (dst, im.size[0], im.size[1], os.path.getsize(dst) // 1024,
         os.path.getsize(src) // 1024))

# 打包
zp = 'chars/真值表_分角色.zip'
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in paths:
        z.write(p, os.path.basename(p))
    z.write(dst, os.path.basename(dst))
print('打包：%s %d KB' % (zp, os.path.getsize(zp) // 1024))
