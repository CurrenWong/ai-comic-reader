# -*- coding: utf-8 -*-
"""生成五页「待确认头图」拼图：未认出的头（红框）+ 已确认的锚点头（绿框），一眼可人工判定。

纯本地 PIL，不调模型。
输出：data/tmp/interp5c/五页_待确认头图拼图.jpg
"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
from PIL import Image, ImageDraw, ImageFont

D = json.load(io.open('data/tmp/interp5c/d_layer.json', encoding='utf-8'))
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
truth = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}

try:
    F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15)
    FS = ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc', 17)
except Exception:
    F = FS = ImageFont.load_default()

CELL_W, CELL_H, PAD, COLS = 230, 250, 14, 6
items = []
for r in D:
    hf = r.get('head_match')
    if not hf:
        continue
    p = os.path.join(ROOT, hf.replace('/', os.sep))
    if not os.path.exists(p):
        continue
    ident = r.get('identity')
    confirmed = bool(ident) and ident != '未知角色'
    items.append({
        'page': r['page'], 'ref': r['ref'], 'file': hf, 'path': p,
        'ident': ident if confirmed else None,
        'cand': r.get('best'), 'z': r.get('score'),
        'ens': r.get('head_ens') or '', 'suspect': '疑似' in (r.get('label') or ''),
        'truth': truth.get(hf),
    })
items.sort(key=lambda x: (x['page'], x['ref']))
rows = (len(items) + COLS - 1) // COLS
W = COLS * (CELL_W + PAD) + PAD
H = rows * (CELL_H + PAD) + PAD + 46
canvas = Image.new('RGB', (W, H), 'white')
dr = ImageDraw.Draw(canvas)
dr.text((PAD, 12), '五页待确认头图｜绿框=已确认（真值表/头框判定）　红框=未认出（需人工判定）　'
                   '黄框=疑似　标签第二行=最像角色(z值)',
        font=FS, fill='black')
for i, it in enumerate(items):
    r, c = divmod(i, COLS)
    x = PAD + c * (CELL_W + PAD)
    y = 46 + PAD + r * (CELL_H + PAD)
    try:
        im = Image.open(it['path']).convert('RGB')
    except Exception:
        continue
    im.thumbnail((CELL_W - 12, CELL_H - 56))
    ix = x + (CELL_W - im.width) // 2
    iy = y + 4
    canvas.paste(im, (ix, iy))
    box = [x, y, x + CELL_W - 6, y + CELL_H - 6]
    if it['ident']:
        col = (0, 150, 60)
    elif it['suspect']:
        col = (220, 150, 0)
    else:
        col = (210, 40, 40)
    dr.rectangle(box, outline=col, width=3)
    t1 = 'p%d %s → %s' % (it['page'], it['ref'], it['ident'] or ('疑似' if it['suspect'] else '?'))
    dr.text((x + 6, y + CELL_H - 50), t1, font=F, fill=col)
    t2 = '%s z=%s' % (it['cand'] or '—', it['z'] if it['z'] is not None else '—')
    dr.text((x + 6, y + CELL_H - 30), t2, font=F, fill=(60, 60, 60))
    t3 = os.path.basename(it['file'])
    dr.text((x + 6, y + CELL_H - 12), t3, font=F, fill=(120, 120, 120))
out = 'data/tmp/interp5c/五页_待确认头图拼图.jpg'
canvas.save(out, quality=92)
print('输出 %s（%d 个头，%d 行 × %d 列）' % (out, len(items), rows, COLS))
from collections import Counter
print('分类:', Counter('已确认' if it['ident'] else ('疑似' if it['suspect'] else '未认出')
                     for it in items))
