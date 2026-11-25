# -*- coding: utf-8 -*-
"""更正版：按真实数据出明王的资料
① 明王真实台词页（name_locations.json 19 页 / ocr 17 页）→ 页面拼图，标出名字出现画格
② 这些页上的全部头图 → 供手选真明王
"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
OUT = 'chars/新角色'
NAME = '明王'
os.makedirs(OUT, exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)

loc = json.load(io.open('data/tmp/name_locations.json', encoding='utf-8'))
loc2 = json.load(io.open('data/tmp/name_locations_ocr.json', encoding='utf-8'))
V = loc[NAME]
pages = sorted(set(V['pages']) | set(loc2[NAME]['pages']))
pnl = {}
for pg, pid in V.get('panels', []):
    pnl.setdefault(int(pg), set()).add(str(pid))
for pg, pid in loc2[NAME].get('panels', []):
    pnl.setdefault(int(pg), set()).add(str(pid))
print('%s 台词页 %d 个：%s' % (NAME, len(pages), pages))
print('  其中名字确切落在某些画格的页：%s'
      % sorted(p for p in pages if p in pnl))

prow = {}
for l in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(l)
    prow[int(r['page'])] = r
hrow = {}
# 注意：data/heads.jsonl 只覆盖 298 页（旧版残留），全量用 heads_v4 文件名
# 命名规则 pXXXX_画格号_序号.jpg
for fn in os.listdir(H4):
    if not fn.endswith('.jpg'):
        continue
    try:
        pg, pa, _ = fn[:-4].split('_')[:3]
        hrow.setdefault(int(pg), []).append(fn)
    except Exception:
        continue
print('heads_v4 覆盖页数 %d' % len(hrow))

# ---------- 页面拼图 ----------
COLS, CW, CH = 5, 300, 440
PER = COLS * 2
for i in range(0, len(pages), PER):
    chunk = pages[i:i + PER]
    rows_n = (len(chunk) + COLS - 1) // COLS
    im = Image.new('RGB', (COLS * CW, 76 + rows_n * CH), (245, 245, 248))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 76], fill=(20, 60, 100))
    d.text((10, 6), '明王：台词页原页（第 %d 页 / 共 %d 页）'
           % (i // PER + 1, (len(pages) + PER - 1) // PER), fill=(255, 255, 255),
           font=F_T)
    d.text((10, 30), '红框=「明王」二字出现的确切画格 ｜ 明王在漫画后段登场'
           '（第 891–895 页连续 5 页有台词，是最可能露脸处）', fill=(200, 225, 250),
           font=F_S)
    d.text((10, 50), '页号：%s' % (' '.join('p%d' % p for p in chunk)),
           fill=(170, 200, 235), font=F_C)
    for j, pg in enumerate(chunk):
        r = prow.get(pg)
        if not r:
            continue
        t = Image.open(r['file']).convert('RGB')
        W, H = t.size
        t2 = t.copy()
        dd = ImageDraw.Draw(t2)
        for p_dict in r['panels']:
            if str(p_dict['id']) in pnl.get(pg, set()):
                x, y, w, h = p_dict['bbox']
                dd.rectangle([x / 1000 * W, y / 1000 * H, (x + w) / 1000 * W,
                              (y + h) / 1000 * H], outline=(230, 30, 30), width=7)
        t2.thumbnail((CW - 12, CH - 34))
        x0 = (j % COLS) * CW + 6
        y0 = 76 + (j // COLS) * CH + 4
        im.paste(t2, (x0, y0))
        d.rectangle([x0, y0, x0 + t2.width, y0 + t2.height], outline=(120, 120, 120))
        d.text((x0, y0 + t2.height + 2),
               'p%d  %s' % (pg, r.get('chapter', '')[:16]), fill=(40, 40, 40),
               font=F_C)
    im.save(os.path.join(OUT, '%s_台词页原页_第%d页.jpg'
                         % (NAME, i // PER + 1)), quality=88)
    print('-> %s_台词页原页_第%d页.jpg' % (NAME, i // PER + 1))

# ---------- 这些页上的头图 ----------
allh = []
for pg in pages:
    allh += hrow.get(pg, [])
allh = list(dict.fromkeys(allh))
COLS, ROWS_N, CW, CH = 12, 6, 130, 152
PER = COLS * ROWS_N
for i in range(0, len(allh), PER):
    chunk = allh[i:i + PER]
    rows_n = (len(chunk) + COLS - 1) // COLS
    im = Image.new('RGB', (COLS * CW, 58 + rows_n * (CH + 18)), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 44], fill=(20, 90, 60))
    d.text((8, 5), '明王台词页上的全部头图 第 %d 页（本页 %d 张 / 共 %d）'
           % (i // PER + 1, len(chunk), len(allh)), fill=(255, 255, 255), font=F_T)
    d.text((8, 27), '绿框=名字出现画格内的头图（最可能是他）｜ 请从中挑出真正的明王',
           fill=(215, 245, 225), font=F_S)
    for j, h in enumerate(chunk):
        x, y = (j % COLS) * CW, 58 + (j // COLS) * (CH + 18)
        pg = int(h.split('_')[0])
        pa = h.split('_')[1]
        t = Image.open(H4 + h).convert('RGB')
        t.thumbnail((CW - 6, CH - 6))
        im.paste(t, (x + 3, y + 1))
        hit = pa in pnl.get(pg, set())
        d.rectangle([x + 3, y + 1, x + 3 + t.width, y + 1 + t.height],
                    outline=(20, 140, 70) if hit else (190, 190, 190),
                    width=2 if hit else 1)
        d.text((x + 3, y + CH - 2), h[:12], fill=(60, 60, 60), font=F_C)
    im.save(os.path.join(OUT, '%s_台词页头图_第%d页.jpg' % (NAME, i // PER + 1)),
            quality=88)
print('-> %s_台词页头图_第*.jpg（共 %d 张）' % (NAME, len(allh)))

# 更新人物卡
CH_PATH = 'data/characters.json'
chars = json.load(io.open(CH_PATH, encoding='utf-8'))
chars['characters'][NAME].update({
    'pages': len(pages),
    'pages_list': pages,
    'panels_with_name': sorted([[p, sorted(v)] for p, v in pnl.items()]),
    'related_heads': len(allh),
    'appearance': '红棕长发、高束发髻、黄绿竖瞳、额间朱砂红痣、金色长条耳坠'
                  '（用户上传人物卡 VLM 读图；未经漫画原页核实）',
    'status': '待确认：参考图（社媒风格人物卡）与漫画画风不一致，'
              '头图级检索结果不可信；请在台词页头图中手选'})
json.dump(chars, io.open(CH_PATH, 'w', encoding='utf-8'), ensure_ascii=False,
          indent=1)
print('-> data/characters.json 已更新明王的真实页号')
