# -*- coding: utf-8 -*-
"""渲染唯一真值表成图片：一人一段，图上标页码，右侧给页码清单。
超过 12 张自动换行。

输出：chars/真值表.png、data/tmp/truth_final_render.jpg
"""
import io
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

final0 = json.load(open('data/truth_final.json', encoding='utf-8'))
PEOPLE = list(final0['person'].keys())  # 动态：加角色不用改代码
COLOR = {'清凝': (59, 130, 246), '老君': (234, 88, 12), '无限': (16, 185, 129),
         '玄离': (168, 85, 247)}
PER_LINE = 12

final = json.load(open('data/truth_final.json', encoding='utf-8'))


def load_font(name, size):
    try:
        return ImageFont.truetype('C:/Windows/Fonts/%s' % name, size)
    except Exception:
        return ImageFont.load_default()


f_title = load_font('msyhbd.ttc', 26)
f_sub = load_font('msyh.ttc', 16)
f_name = load_font('msyhbd.ttc', 21)
f_cap = load_font('msyh.ttc', 13)
f_small = load_font('msyh.ttc', 12)

ROWS = [p for p in PEOPLE if final['person'].get(p, {}).get('entries')]


def chunk(lst, n):
    return [lst[i:i + n] for i in range(0, len(lst), n)]


# 先算每人的行数与页码清单，用于尺寸
layout = {}
for p in ROWS:
    ents = final['person'][p]['entries']
    lines = chunk(ents, PER_LINE)
    pg = final['person'][p]['pages']
    pl, cur = [], []
    for q in pg:
        cur.append('p%d' % q)
        if len(cur) == 6:
            pl.append(' '.join(cur))
            cur = []
    if cur:
        pl.append(' '.join(cur))
    if not pl:
        pl = ['（上传参考图，无页码）']
    layout[p] = (lines, pl)

tmp = Image.new('RGB', (10, 10))
td = ImageDraw.Draw(tmp)
side_w = max(td.textlength(ln, font=f_small) for ls in layout.values()
              for ln in ls[1]) + 34

CELL = 132
CAP = 30
PAD = 18
HEAD = 84
LEFT = 84
maxn = max(len(grp) for l, _ in layout.values() for grp in l)
W = int(PAD * 2 + LEFT + maxn * CELL + side_w)
H = HEAD + sum(len(layout[p][0]) * (CELL + CAP + 8) + 26 for p in ROWS) + PAD + 12

sheet = Image.new('RGB', (W, H), (250, 251, 252))
d = ImageDraw.Draw(sheet)

d.rectangle([0, 0, W, HEAD], fill=(17, 24, 39))
d.text((PAD, 16), '人物真值表（唯一版）', fill=(255, 255, 255), font=f_title)
d.text((PAD, 50), '清凝 %d · 老君 %d · 无限 %d · 玄离 %d ＝ 共 %d 条 ｜ %s'
       % (final['person']['清凝']['n'], final['person']['老君']['n'],
          final['person']['无限']['n'], final['person']['玄离']['n'],
          final['total'], final['built']), fill=(156, 163, 175), font=f_sub)

y = HEAD
for p in ROWS:
    d0 = final['person'][p]
    col = COLOR.get(p, (100, 116, 139))
    lines, pl = layout[p]
    d.rectangle([PAD, y + 6, PAD + 5, y + CELL - 4], fill=col)
    d.text((PAD + 14, y + 2), p, fill=(15, 23, 42), font=f_name)
    d.text((PAD + 14, y + 32), '%d 张 · %d 页' % (d0['n'], d0['page_count']),
           fill=(107, 114, 128), font=f_small)

    for li, grp in enumerate(lines):
        x = PAD + LEFT
        yy = y + li * (CELL + CAP + 8)
        for e in grp:
            f = e['file']
            if os.path.exists(f):
                im = Image.open(f).convert('RGB')
                im.thumbnail((CELL - 12, CELL - 12))
                sheet.paste(im, (x + (CELL - im.width) // 2, yy))
            d.rectangle([x + 2, yy - 2, x + CELL - 4, yy + CELL - 6],
                        outline=(226, 229, 233))
            d.text((x + 4, yy + CELL - 4), 'p%s' % (e['page'] or '参考图'),
                   fill=(107, 114, 128), font=f_cap)
            x += CELL

    sx = PAD + LEFT + maxn * CELL + 12
    d.text((sx, y + 2), '页码', fill=(15, 23, 42), font=f_name)
    for i, ln in enumerate(pl):
        d.text((sx, y + 34 + i * 19), ln, fill=(71, 85, 105), font=f_small)
    y += len(lines) * (CELL + CAP + 8) + 26

d.text((PAD, H - 24),
       '来源：清凝/老君/玄离 = 用户确认图 ｜ 无限 = 用户点名（heads_v4）＋ 上传参考图',
       fill=(148, 163, 184), font=f_small)

sheet.save('chars/真值表.png')
sheet.save('data/tmp/truth_final_render.jpg', quality=94)
print('-> chars/真值表.png、data/tmp/truth_final_render.jpg', sheet.size)
