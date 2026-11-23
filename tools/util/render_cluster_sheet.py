# -*- coding: utf-8 -*-
"""从已保存的簇成员清单出拼图（自动分页，标注张数），不重跑聚类。

输入：data/clusters/unknown_clusters.json（无锚点大簇）
      可选 data/clusters/head_clusters.json
输出：chars/头图聚类/未知角色_XX_..._pN.jpg
"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
COLS, ROWS = 12, 6                 # 每页最多 72 张
CELL = 150
FONT = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
OUT = 'chars/头图聚类'


def sheet(files, path, title):
    """一页最多 COLS*ROWS 张；调用方负责分页。"""
    files = files[:COLS * ROWS]
    rows_n = (len(files) + COLS - 1) // COLS
    im = Image.new('RGB', (COLS * CELL, rows_n * (CELL + 18) + 26), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((6, 5), title, fill=(150, 0, 0), font=FONT)
    for k, f in enumerate(files):
        t = Image.open(f).convert('RGB')
        t.thumbnail((CELL - 6, CELL - 6))
        x, y = (k % COLS) * CELL, 26 + (k // COLS) * (CELL + 18)
        im.paste(t, (x + 3, y + 2))
        d.text((x + 3, y + CELL - 2), os.path.basename(f)[:9],
               fill=(90, 90, 90), font=FONT)
    im.save(path, quality=92)
    print('   -> %s（%d 张）' % (path, len(files)))


def paginate(files, base, title, pages_needed=True):
    """自动分页：页数 >1 时文件名在扩展名前加 _pN。"""
    per = COLS * ROWS
    root, ext = os.path.splitext(base)
    n_pages = max(1, (len(files) + per - 1) // per)
    for i in range(n_pages):
        chunk = files[i * per:(i + 1) * per]
        if len(chunk) == 0:
            continue
        p = base if n_pages == 1 else '%s_p%d%s' % (root, i + 1, ext)
        t = title if n_pages == 1 else '%s（第 %d/%d 页，%d–%d 张，共 %d 张）' % (
            title, i + 1, n_pages, i * per + 1, i * per + len(chunk), len(files))
        sheet(chunk, p, t)


unk = json.load(io.open('data/clusters/unknown_clusters.json', encoding='utf-8'))
print('无锚点大簇 %d 个（张数 ≥10）' % len(unk))
unk.sort(key=lambda c: -c['n'])
for k, c in enumerate(unk):
    base = os.path.join(OUT, '簇%04d_%d张%s.jpg'
                        % (c['cluster'], c['n'], '_未知角色' if k < 8 else ''))
    paginate(sorted(c['files']), base,
             '无锚点簇 #%d：%d 张（潜在未登记角色，需人眼确认）'
             % (c['cluster'], c['n']))

# 再为最初那个 75 张的簇单独出一份带页码清单的说明
c = next(x for x in unk if x['cluster'] == 1294)
print('\n簇 1294：%d 张，已由用户确认（除 0247_3_1、0302_3_2）为清凝' % c['n'])
print('  末 3 张（未显示过）：%s'
      % [os.path.basename(f) for f in sorted(c['files'])[72:]])
