# -*- coding: utf-8 -*-
"""挑 30 张「非五个主要角色」的头图给用户确认：A 语境支持（该格 VLM 只叫出其他角色）
   + B 边界认领（现行规则刚好过线，最可能认错）"""
import io
import json
import os
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/unknown30'
os.makedirs(OUT, exist_ok=True)
FIVE = {'清凝', '老君', '无限', '玄离', '明王'}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
CH = sorted({str(p) for p in T['person']})
IDX = {c: np.array([hidx[f] for f in hf if ident.get(f) == c]) for c in CH}
TAU = 0.90

# ---- A：该格 VLM 只叫出其他角色（无五人名）→ 格内头图 ----
panel_names = {}
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    pg = None
    for part in str(r.get('file') or '').replace('\\', '/').split('/'):
        if part.startswith('p') and part[1:5].isdigit():
            pg = int(part[1:5])
    for pn in ((r.get('vlm') or {}).get('panels') or []):
        nm = {str(c.get('name')) for c in (pn.get('chars') or [])
              if c.get('name') and not str(c.get('name')).startswith('unknown')}
        if nm and pg is not None:
            panel_names[(pg, str(pn.get('id')))] = nm
A = []
for l in io.open('data/heads_v4.jsonl', encoding='utf-8'):
    r = json.loads(l)
    nm = panel_names.get((r['page'], str(r['panel'])))
    if not nm or (nm & FIVE):
        continue
    for h in r.get('heads') or []:
        if h['file'] not in ident:
            A.append({'file': h['file'], 'page': r['page'], 'src': 'A语境',
                      'ctx': '/'.join(sorted(nm)), 'desc': h.get('desc')})
print('A 语境支持候选 %d 张' % len(A))

# ---- B：未标注头图里，现行规则刚好过线（0.90–0.935）----
B = []
for f in hf:
    if f in ident:
        continue
    sc = {c: float(np.sort(H[IDX[c]] @ H[hidx[f]])[-3:].mean()) for c in CH}
    b = max(sc, key=sc.get)
    if 0.90 <= sc[b] < 0.935:
        B.append({'file': f, 'page': int(os.path.basename(f)[:4]), 'src': 'B边界',
                  'claim': b, 'score': round(sc[b], 3), 'desc': None})
print('B 边界认领候选 %d 张' % len(B))

# ---- 选 30：A 优先（最多 14），B 按分数降序补齐（跨角色均衡）----
import random
random.seed(11)
sel = A[:14] if len(A) >= 14 else A[:]
byc = defaultdict(list)
for x in B:
    byc[x['claim']].append(x)
need = 30 - len(sel)
take = []
for c in CH:
    take += byc[c][:max(1, need // len(CH))]
take = take[:need]
while len(take) < need:
    for x in B:
        if x not in take and x not in sel:
            take.append(x)
        if len(take) >= need:
            break
sel += take
print('最终选 %d 张（A %d ｜ B %d）' % (len(sel), sum(1 for x in sel if x['src'].startswith('A')),
                                     sum(1 for x in sel if x['src'].startswith('B'))))


def font(sz, bold=False):
    for p in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


cols, cell, pad = 6, 250, 10
rows = (len(sel) + cols - 1) // cols
sheet = Image.new('RGB', (cols * (cell + pad) + 20, rows * (cell + 76) + 96), 'white')
d = ImageDraw.Draw(sheet)
d.text((14, 12), '30 张「非五个主要角色」候选 —— 请确认', font=font(30, True), fill='black')
d.text((14, 52), 'A语境 = 该格 VLM 只叫出其他角色的名字（如 罗小白/谛听/阿根）· '
       'B边界 = 现行规则分数刚好过线 0.90–0.935（最可能认错）',
       font=font(17), fill=(90, 100, 110))
d.text((14, 74), '回话：确认哪些确实不是五人，例如「1,3,5,7,9,11 确认」或「A 组全对」；'
       '确认后我写进真值表「未知角色」桶', font=font(17), fill=(190, 40, 40))
for i, x in enumerate(sel, 1):
    r0, cc = divmod(i - 1, cols)
    ox, oy = 16 + cc * (cell + pad), 100 + r0 * (cell + 76)
    try:
        im = Image.open(x['file']).convert('RGB')
        s = cell / max(im.size)
        sheet.paste(im.resize((max(1, int(im.size[0] * s)), max(1, int(im.size[1] * s)))),
                    (ox, oy))
    except Exception:
        continue
    col = (30, 110, 190) if x['src'].startswith('A') else (200, 90, 20)
    d.rectangle([ox - 2, oy - 2, ox + cell + 2, oy + cell + 2], outline=col, width=3)
    d.rectangle([ox - 2, oy - 30, ox + 66, oy - 2], fill=col)
    d.text((ox + 6, oy - 28), '#%d' % i, font=font(22, True), fill=(255, 255, 255))
    lab = ('A｜%s' % x['ctx']) if x['src'].startswith('A') else \
        ('B｜现行认成 %s %.3f' % (x['claim'], x['score']))
    d.text((ox, oy + cell + 4), 'p%d ｜ %s' % (x['page'], lab[:40]),
           font=font(16, True), fill=col)
    if x.get('desc'):
        d.text((ox, oy + cell + 24), x['desc'][:34], font=font(14), fill=(110, 120, 130))
p = os.path.join(OUT, '待确认30张_非五人.jpg')
sheet.save(p, quality=88)
json.dump(sel, io.open(os.path.join(OUT, 'candidates.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('-> %s %s ｜ 清单 %s/candidates.json' % (p, sheet.size, OUT))
