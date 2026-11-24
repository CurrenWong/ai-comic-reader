# -*- coding: utf-8 -*-
"""最终版：可视化角色的优先级榜 + 精确线索卡（OCR 文本框 ∩ 画格）。"""
import io
import json
import os
from collections import defaultdict

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
OUT = 'chars/名字线索'
os.makedirs(OUT, exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 17)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)

loc = json.load(io.open('data/tmp/name_locations_ocr.json', encoding='utf-8'))
OCRJ = json.load(io.open('data/tmp/ocr_words.json', encoding='utf-8'))
ocrw = dict(OCRJ['word_top'])
ocrw.update(OCRJ.get('names', {}))
by_page = defaultdict(list)
by_panel = defaultdict(list)
for h in os.listdir(H4):
    p, pa, k = h[:-4].split('_')[:3]
    by_page[int(p)].append(h)
    by_panel[(int(p), pa)].append(h)

KNOWN = ['老君', '清凝', '无限', '玄离']
rows = []
for nm, v in loc.items():
    if nm not in v.get('pages', []) and not v['pages']:
        continue
    pages = v['pages']
    nh_page = sum(len(by_page.get(p, [])) for p in pages)
    nh_panel = v['n_panel_heads']
    rows.append({'name': nm, 'count': ocrw.get(nm, 0), 'n_pages': len(pages),
                 'n_panel': len(v['panels']), 'n_panel_heads': nh_panel,
                 'n_page_heads': nh_page,
                 'kind': '已标注' if nm in KNOWN else
                         ('非角色（纯文字页）' if nh_page == 0 else '待标注'),
                 'pages': pages, 'panels': v['panels']})
rows.sort(key=lambda r: -(r['n_page_heads'] if r['kind'] == '待标注' else 0))
vis = [r for r in rows if r['kind'] == '待标注']
nonvis = [r for r in rows if r['kind'] == '非角色（纯文字页）']
known = [r for r in rows if r['kind'] == '已标注']

W, H = 1400, 96 + 32 * (len(vis) + len(nonvis) + len(known) + 6)
im = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(im)
d.rectangle([0, 0, W, 48], fill=(20, 60, 90))
d.text((12, 8), '主要角色词频榜（最终版）｜ 台词来自 OCR 全部 1028 页',
       fill=(255, 255, 255), font=F_T)
d.text((12, 28), '台词次数=jieba 统计；提到页数=台词出现页；相关头图=那些页上的头图总数',
       fill=(205, 230, 245), font=F_S)
y = 60
d.text((12, y), '【待标注】名字           台词次数  提到页数  相关头图  建议顺序',
       fill=(170, 40, 40), font=F_C)
y += 26
for i, r in enumerate(vis, 1):
    d.text((12, y), '%-18s %6d   %6d   %6d     第 %d 个'
           % (r['name'], r['count'], r['n_pages'], r['n_page_heads'], i),
           fill=(140, 30, 30), font=F_C)
    y += 32
d.text((12, y), '【已标注】名字           台词次数  提到页数  相关头图',
       fill=(40, 110, 60), font=F_C)
y += 26
for r in known:
    d.text((12, y), '%-18s %6d   %6d   %6d'
           % (r['name'], r['count'], r['n_pages'], r['n_page_heads']),
           fill=(40, 110, 60), font=F_C)
    y += 32
d.text((12, y), '【非角色】名字           台词次数  提到页数  相关头图（=0 说明是纯文字页上的名字）',
       fill=(120, 120, 120), font=F_C)
y += 26
for r in nonvis:
    d.text((12, y), '%-18s %6d   %6d   %6d'
           % (r['name'], r['count'], r['n_pages'], r['n_page_heads']),
           fill=(120, 120, 120), font=F_C)
    y += 32
im.save(os.path.join(OUT, '主要角色优先级_最终.jpg'), quality=92)
print('-> %s/主要角色优先级_最终.jpg' % OUT)
for i, r in enumerate(vis, 1):
    print('  第%d个：%s（台词 %d 次，%d 页，相关头图 %d）'
          % (i, r['name'], r['count'], r['n_pages'], r['n_page_heads']))

# 精确线索卡：命中画格内的头图 + 该页其余头图（分开标注）
for r in vis:
    files = []
    for p, pid in r['panels']:
        for h in by_panel.get((p, pid), []):
            files.append((p, pid, h, True))
    seen = set()
    pagefiles = []
    for p in r['pages']:
        for h in by_page.get(p, []):
            if h not in seen:
                pagefiles.append((p, '', h, False))
    pagefiles = [x for x in pagefiles if x[2] not in {f[2] for f in files}]
    allf = files + pagefiles
    if not allf:
        continue
    COLS, ROWS_N, CW, CH = 12, 6, 130, 152
    PER = COLS * ROWS_N
    for i in range(0, len(allf), PER):
        chunk = allf[i:i + PER]
        rows_n = (len(chunk) + COLS - 1) // COLS
        im = Image.new('RGB', (COLS * CW, rows_n * (CH + 18) + 58), (255, 255, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, COLS * CW, 44], fill=(90, 30, 70))
        d.text((8, 5), '「%s」线索卡 第 %d 页 ｜ 台词 %d 次 / %d 页 ｜ 共 %d 张'
               % (r['name'], i // PER + 1, r['count'], r['n_pages'], len(allf)),
               fill=(255, 255, 255), font=F_T)
        d.text((8, 27), '紫框=台词所在画格内的头图（最可能是他）｜灰框=同页其余头图（次要线索）',
               fill=(245, 215, 235), font=F_S)
        for j, (p, pid, h, hit) in enumerate(chunk):
            x, y = (j % COLS) * CW, 58 + (j // COLS) * (CH + 18)
            t = Image.open(H4 + h).convert('RGB')
            t.thumbnail((CW - 6, CH - 6))
            im.paste(t, (x + 3, y + 1))
            d.rectangle([x + 3, y + 1, x + 3 + t.width, y + 1 + t.height],
                        outline=(150, 30, 110) if hit else (190, 190, 190),
                        width=2 if hit else 1)
            d.text((x + 3, y + CH - 2), 'p%s格%s' % (p, pid or '-'),
                   fill=(60, 60, 60), font=F_S)
        im.save(os.path.join(OUT, '%s_线索卡_第%d页.jpg' % (r['name'], i // PER + 1)),
                quality=88)
    print('  %s：%d 张（含 %d 张命中格内）→ %s/%s_线索卡_第*.jpg'
          % (r['name'], len(allf), len(files), OUT, r['name']))
json.dump(rows, io.open('data/tmp/char_priority_final.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
