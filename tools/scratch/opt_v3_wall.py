# -*- coding: utf-8 -*-
"""按 V3（类别标准化 + 未知簇竞争）重出 107 张头图墙：五人组 + 未知簇组（按簇大小排序）。"""
import glob
import io
import json
import os
import re
import zipfile
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/pilot5'
V = json.load(io.open(os.path.join(OUT, 'variants.json'), encoding='utf-8'))
P = V['P']
# 与文件对齐
used, items = set(), []
FILES = defaultdict(list)
for p in glob.glob(os.path.join(OUT, 'rerun_*_g*_h*.jpg')):
    mm = re.match(r'rerun_(.+)_g(\d+)_h(\d+)\.jpg$', os.path.basename(p))
    if mm:
        FILES[(mm.group(1), int(mm.group(2)))].append((int(mm.group(3)), p))
for k in FILES:
    FILES[k].sort()
for m in P:
    cand = [p for _, p in FILES.get((m['tag'], m['panel']), []) if p not in used]
    if not cand:
        continue
    used.add(cand[0])
    items.append({**m, 'file': cand[0],
                  'h': int(re.search(r'_h(\d+)\.jpg$', cand[0]).group(1))})

# V3 标签：未知簇 → 簇N
for x in items:
    if x.get('v1') and x.get('cluster') is not None:
        x['v3'] = x['v1'] if (x.get('v1_margin') or 0) >= 0.35 else '未知簇%d' % x['cluster']
    else:
        x['v3'] = '未知簇%d' % (x.get('cluster') or 0)
# 但 variants.json 里已按"锚点胜/簇胜"判定过；用 dist 的一致性校验
cnt = Counter(x['v3'] for x in items)
print('V3 分布：%s' % dict(cnt))

GROUPS = ['清凝', '老君', '玄离', '无限', '明王']
clusters = sorted([g for g in cnt if g.startswith('未知簇')], key=lambda g: -cnt[g])
order = GROUPS + clusters


def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_h, f_t, f_s = font(26, True), font(15, True), font(13)
CELL, COLS, PAD = 128, 10, 8
rows = sum(1 + (cnt[g] + COLS - 1) // COLS for g in order if cnt[g])
W = COLS * (CELL + PAD) + PAD + 20
sheet = Image.new('RGB', (W, rows * (CELL + PAD + 34) + 110), 'white')
d = ImageDraw.Draw(sheet)
d.text((16, 14), '头图墙 V3：先把「不属于这五人」的挑出来（未知簇=潜在新角色）', font=f_h,
       fill='black')
d.text((16, 52), '每组内按相似度降序。每个未知簇很可能对应一个真实角色——'
       '请给人数多的簇起名（如「未知簇27 有20张」→ 告诉我是谁）', font=f_s, fill=(110, 120, 132))
d.text((16, 74), 'V0(现状) 清凝+老君占 59%  →  V3 只占 5%，且 229 锚点留一仍 100% 正确',
       font=f_s, fill=(190, 50, 40))
y = 106
cluster_manifest = {}
for g in order:
    lst = [x for x in items if x['v3'] == g]
    if not lst:
        continue
    lst.sort(key=lambda x: -(x.get('sim') or 0))
    col = (215, 45, 35) if g in GROUPS else (60, 110, 190)
    d.rectangle([16, y, 16 + 250, y + 26], fill=col)
    d.text((22, y + 3), '%s  %d 张' % (g, len(lst)), font=f_t, fill=(255, 255, 255))
    if g in GROUPS:
        d.text((276, y + 4), '（五人之一）', font=f_s, fill=(110, 120, 132))
    else:
        d.text((276, y + 4), '← 潜在新角色，请命名', font=f_s, fill=(60, 110, 190))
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
        page = x['tag'].split('_p')[-1]
        d.text((ox, oy + CELL + 2), '%.2f' % (x.get('sim') or 0), font=f_t, fill=col)
        d.text((ox, oy + CELL + 19), 'p%s-%d-%d' % (page, x['panel'], x['h']), font=f_s,
               fill=(120, 130, 145))
        cluster_manifest.setdefault(g, []).append(
            {'file': x['file'], 'page': page, 'panel': x['panel'], 'h': x['h'],
             'sim': x.get('sim'), 'desc': x.get('desc')})
    y += ((len(lst) + COLS - 1) // COLS) * (CELL + PAD + 34)
wall = os.path.join(OUT, '头图墙_V3_未知簇版.jpg')
sheet.save(wall, quality=90)
print('墙 %s %s %d KB' % (wall, sheet.size, os.path.getsize(wall) // 1024))

json.dump(cluster_manifest, io.open(os.path.join(OUT, 'wall_v3_manifest.json'), 'w',
                                    encoding='utf-8'), ensure_ascii=False, indent=1)
z = os.path.join(OUT, '头图墙V3_未知簇版.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    f.write(wall, os.path.basename(wall))
    for g, lst in cluster_manifest.items():
        for x in lst:
            f.write(x['file'], '簇_%s/%s' % (g.replace('未知簇', 'unknown'), 
                                            os.path.basename(x['file'])))
print('zip %s %d KB' % (z, os.path.getsize(z) // 1024))
print('\n未知簇（按大小）：%s' % {g: cnt[g] for g in clusters})
