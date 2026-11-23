# -*- coding: utf-8 -*-
"""合并出新真值表 v3：
  · 清凝 / 老君 / 玄离 —— 沿用你已确认的那一版（git f14983a 的 truth_v2.json）
  · 无限             —— 只用你上传的 4 张参考图（外加你早前确认过的 p223 绷带伤员，单独标注）

输出：data/truth_v3.json、chars/真值表v3.md、data/tmp/truth_v3.jpg
"""
import io
import json
import os
import shutil
import subprocess
import time

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
PEOPLE = ['清凝', '老君', '无限', '玄离']

old = json.load(open('data/tmp/truth_v2_confirmed.json', encoding='utf-8'))
assign = old['assign']

# 无限 = 你上传的 4 张（外加你早前确认过的 p223，单独标注）
REFS = ['data/refs/wuxian_L1.jpg', 'data/refs/wuxian_L2.jpg',
        'data/refs/wuxian_L3.jpg', 'data/refs/wuxian_L4.jpg']
P223 = [f for f in assign if '0223_3_1' in f]

new = {}
for f, v in assign.items():
    p = v[0]
    if p == '无限':
        continue                       # 旧的无限桶整体作废
    new[f] = list(v)

for f in REFS:
    if os.path.exists(f):
        new[f] = ['无限', 1.0, 1.0, '确认']
for f in P223:
    new[f] = ['无限', 1.0, 1.0, '确认(早前Q67)']

desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

per = {p: [] for p in PEOPLE}
for f, v in new.items():
    if v[0] in per:
        per[v[0]].append(f)

pages = {p: sorted({page_of.get(f) for f in per[p] if f in page_of}) for p in PEOPLE}

final = {'built': time.strftime('%Y-%m-%d %H:%M:%S'), 'person': {}}
for p in PEOPLE:
    fs = sorted(per[p])
    final['person'][p] = {'files': fs, 'n': len(fs), 'pages': pages[p],
                          'page_count': len(pages[p])}

# 参考图不在 heads_v4 里，单独登记
final['refs_wuxian'] = [f for f in REFS if os.path.exists(f)]

json.dump({'assign': new, 'person': final['person'],
           'built': final['built'],
           'note': '清凝/老君/玄离 = 用户已确认版(f14983a)；无限 = 用户上传 4 张参考图 + p223'},
          open('data/truth_v3.json', 'w', encoding='utf-8'), ensure_ascii=False)

L = ['# 真值表 v3', '',
     '> 生成 %s' % final['built'],
     '> 清凝 / 老君 / 玄离：沿用你已确认的那一版',
     '> 无限：你上传的 4 张参考图（+ 早前确认过的 p223 绷带伤员）', '',
     '| 人物 | 头图 | 页数 | 页码范围 |', '|---|---|---|---|']
for p in PEOPLE:
    pg = pages[p]
    rng = ('p%d–p%d' % (pg[0], pg[-1])) if pg else '—'
    L.append('| %s | %d | %d | %s |' % (p, len(per[p]), len(pg), rng))
L += ['', '## 无限（你上传的参考图）', '']
for f in final['refs_wuxian']:
    L.append('- `%s`' % f)
for f in P223:
    L.append('- `%s`（你早前确认的 Q67 绷带伤员，p%s）' % (f, page_of.get(f, '?')))
L += ['', '## 各人物页码', '']
for p in PEOPLE:
    L.append('### %s（%d 张 / %d 页）' % (p, len(per[p]), len(pages[p])))
    L.append('')
    L.append(' '.join('p%d' % x for x in pages[p]))
    L.append('')
io.open('chars/真值表v3.md', 'w', encoding='utf-8').write('\n'.join(L))

# 配图：每人 12 张
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
except Exception:
    font = small = ImageFont.load_default()

CELL = 130
N = 12
W = 170 + CELL * N
H = (CELL + 40) * len(PEOPLE)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for p in PEOPLE:
    fs = per[p]
    step = max(1, len(fs) // N)
    picked = fs[::step][:N]
    d.text((6, y + 6), p, fill=(20, 20, 20), font=font)
    d.text((6, y + 32), '%d 张 / %d 页' % (len(fs), len(pages[p])),
           fill=(110, 110, 110), font=small)
    if p == '无限':
        d.text((6, y + 52), '你上传的参考图', fill=(200, 0, 0), font=small)
    x = 170
    for f in picked:
        if os.path.exists(f):
            im = Image.open(f).convert('RGB')
            im.thumbnail((CELL - 8, CELL - 26))
            sheet.paste(im, (x + 4, y + 4))
        d.text((x + 4, y + CELL - 24), 'p%s' % page_of.get(f, '—'),
               fill=(120, 120, 120), font=small)
        d.text((x + 4, y + CELL - 10), (desc_of.get(f) or '参考图')[:15],
               fill=(100, 100, 100), font=small)
        x += CELL
    d.line([(0, y + CELL + 32), (W, y + CELL + 32)], fill=(232, 232, 232))
    y += CELL + 40
sheet.save('data/tmp/truth_v3.jpg', quality=93)

print('生成 data/truth_v3.json、chars/真值表v3.md、data/tmp/truth_v3.jpg')
for p in PEOPLE:
    print('  %-4s %4d 张 / %3d 页' % (p, len(per[p]), len(pages[p])))
print('  合计 %d 张' % sum(len(per[p]) for p in PEOPLE))
