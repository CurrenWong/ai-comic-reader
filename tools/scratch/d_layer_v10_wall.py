# -*- coding: utf-8 -*-
"""印像 v10：①头图墙（107 张切出来的头，按身份分组+标分数与页/格/头号）②独立头图打包。
   零 API：全部用 v9/v9b 已切好的头图。
"""
import glob
import io
import json
import os
import re
import zipfile
from collections import Counter, defaultdict

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/pilot5'
META = json.load(io.open(os.path.join(OUT, 'rerun_heads_meta.json'), encoding='utf-8'))

# 头图文件 → 按 (tag, panel, h号) 排序
files = defaultdict(list)
for p in glob.glob(os.path.join(OUT, 'rerun_*_g*_h*.jpg')):
    b = os.path.basename(p)
    m = re.match(r'rerun_(.+)_g(\d+)_h(\d+)\.jpg$', b)
    if m:
        files[(m.group(1), int(m.group(2)))].append((int(m.group(3)), p))
for k in files:
    files[k].sort()

# 与 meta 对齐（同 tag/panel 按顺序配）
used, pairs = set(), []
for m in META:
    k = (m['tag'], m['panel'])
    cand = [p for i, p in files.get(k, []) if p not in used]
    if not cand:
        continue
    p = cand[0]
    used.add(p)
    hi = int(re.search(r'_h(\d+)\.jpg$', p).group(1))
    pairs.append({**m, 'file': p, 'h': hi})
print('头图 %d 张，与元数据配上 %d 条' % (sum(len(v) for v in files.values()), len(pairs)))

GROUPS = ['清凝', '老君', '玄离', '无限', '明王', '未定']
byg = defaultdict(list)
for x in pairs:
    byg[x['name'] or '未定'].append(x)
for g in byg:
    byg[g].sort(key=lambda x: -(x.get('sim') or 0))


def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_h, f_t, f_s = font(26, True), font(15, True), font(13)
CELL, COLS, PAD = 132, 10, 8
# 先算总行数
rows_needed = 0
for g in GROUPS:
    n = len(byg.get(g, []))
    if n:
        rows_needed += 1 + (n + COLS - 1) // COLS
W = COLS * (CELL + PAD) + PAD + 20
Hh = rows_needed * (CELL + PAD + 34) + 96
sheet = Image.new('RGB', (W, Hh), 'white')
d = ImageDraw.Draw(sheet)
d.text((16, 14), '头图墙：%d 张切出来的头（按身份分组，组内按相似度降序）' % len(pairs),
       font=f_h, fill='black')
d.text((16, 52), '每张下方：相似度 + 页-格-头号 + 证据类型。'
       '核对方法：看这张脸是不是该名字的角色；错就在墙上直接圈出来告诉我',
       font=f_s, fill=(110, 120, 132))
y = 92
for g in GROUPS:
    lst = byg.get(g, [])
    if not lst:
        continue
    col = (215, 45, 35) if g != '未定' else (140, 145, 155)
    d.rectangle([16, y, 16 + 200, y + 26], fill=col)
    d.text((22, y + 3), '%s  %d 张' % (g, len(lst)), font=f_t, fill=(255, 255, 255))
    if g != '未定':
        sims = [x.get('sim') or 0 for x in lst]
        d.text((226, y + 4), '相似度 %.2f ~ %.2f' % (min(sims), max(sims)), font=f_s,
               fill=(110, 120, 132))
    y += 34
    for i, x in enumerate(lst):
        r, c = divmod(i, COLS)
        ox = 20 + c * (CELL + PAD)
        oy = y + r * (CELL + PAD + 34)
        try:
            im = Image.open(x['file']).convert('RGB')
        except Exception:
            continue
        s = CELL / max(im.size)
        im2 = im.resize((max(1, int(im.size[0] * s)), max(1, int(im.size[1] * s))))
        sheet.paste(im2, (ox, oy))
        d.rectangle([ox - 1, oy - 1, ox + CELL, oy + CELL], outline=col, width=2)
        page = None
        for r2 in [x['tag']]:
            mm = re.search(r'_p(\d+)$', r2)
            page = mm.group(1) if mm else '?'
        d.text((ox, oy + CELL + 2), '%.2f' % (x.get('sim') or 0), font=f_t, fill=col)
        d.text((ox, oy + CELL + 19), 'p%s-%d-%d' % (page, x['panel'], x['h']), font=f_s,
               fill=(120, 130, 145))
    y += ((len(lst) + COLS - 1) // COLS) * (CELL + PAD + 34)
wall = os.path.join(OUT, '头图墙_107张.jpg')
sheet.save(wall, quality=90)
print('头图墙 %s %s %d KB' % (wall, sheet.size, os.path.getsize(wall) // 1024))

# 打包：头图墙 + 5 张框版 + 107 张独立头图
boxed = sorted(glob.glob(os.path.join(OUT, '*_v9b.jpg')))
z = os.path.join(OUT, 'P0五页_框版+头图墙+独立头图.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    f.write(wall, os.path.basename(wall))
    for b in boxed:
        f.write(b, os.path.basename(b))
    for x in pairs:
        f.write(x['file'], '头图单张/%s_%s' % (x['name'] or '未定',
                                              os.path.basename(x['file'])))
print('zip %s %d KB（含头图墙 + %d 张框版 + %d 张独立头图）'
      % (z, os.path.getsize(z) // 1024, len(boxed), len(pairs)))
print('\n分组：%s' % dict(Counter(x['name'] or '未定' for x in pairs)))
