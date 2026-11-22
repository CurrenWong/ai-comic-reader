# -*- coding: utf-8 -*-
"""修正气泡框语义（x0,y0,x1,y1），重做迁移，修 step04。"""
import io
import json
import os
import shutil
import sys

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

# 1) 从备份恢复 panels.jsonl
baks = sorted([f for f in os.listdir('data') if f.startswith('panels.jsonl.bak-')])
if baks:
    shutil.copy2(os.path.join('data', baks[-1]), 'data/panels.jsonl')
    print('已从备份恢复：', baks[-1])

idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}

# 2) 正确的迁移：格框 x,y,w,h（×3 像素）；气泡框 x0,y0,x1,y1（1× 像素）
rows, n_pan, n_bub = [], 0, 0
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    e = idx.get(int(r['page']))
    if not e or r.get('coord') == '1000':
        rows.append(r)
        continue
    W, H = e['size']
    sx, sy = W * 3.0 / 1000.0, H * 3.0 / 1000.0      # 格框：页面×3 → 1000

    def conv_panel(b):
        x, y, w, h = b
        return [round(x / sx, 1), round(y / sy, 1), round(w / sx, 1), round(h / sy, 1)]

    bx, by = W / 1000.0, H / 1000.0                   # 气泡：页面 1× → 1000

    def conv_bubble(b):
        x0, y0, x1, y1 = b
        return [round(x0 / bx, 1), round(y0 / by, 1), round(x1 / bx, 1), round(y1 / by, 1)]

    for pn in r.get('panels', []):
        if pn.get('bbox'):
            pn['bbox'] = conv_panel(pn['bbox'])
            n_pan += 1
        for bub in pn.get('bubbles', []) or []:
            if bub.get('box'):
                bub['box'] = conv_bubble(bub['box'])
                n_bub += 1
    for bub in r.get('orphan_bubbles', []) or []:
        if bub.get('box'):
            bub['box'] = conv_bubble(bub['box'])
            n_bub += 1
    r['coord'] = '1000'
    rows.append(r)

with io.open('data/panels.jsonl', 'w', encoding='utf-8') as fh:
    for r in rows:
        fh.write(json.dumps(r, ensure_ascii=False) + '\n')
print('迁移 %d 格、%d 气泡' % (n_pan, n_bub))

# 3) 修 step04：in_panel 用 x0,y0,x1,y1 的中心；两处转换分别按点数/框算
P = os.path.join(ROOT, 'tools', 'pipeline', 'step04_bubbles.py')
s = io.open(P, encoding='utf-8').read()

s = s.replace("""def in_panel(nbox, pbbox):
    cx, cy = center([nbox[0], nbox[1], nbox[0] + nbox[2], nbox[1] + nbox[3]])""",
              """def in_panel(nbox, pbbox):
    # 气泡框是 [x0, y0, x1, y1]
    cx, cy = (nbox[0] + nbox[2]) / 2.0, (nbox[1] + nbox[3]) / 2.0""")

s = s.replace("""        for b in bubbles:                      # OCR 是页面 1× 像素 → 0-1000
            if b.get('box'):
                b['box'] = coords.px_to_1000(b['box'], W, H, 1.0)""",
              """        for b in bubbles:                      # OCR 是页面 1× 像素 → 0-1000
            if b.get('box'):
                bx, by = W / 1000.0, H / 1000.0
                x0, y0, x1, y1 = b['box']
                b['box'] = [round(x0 / bx, 1), round(y0 / by, 1),
                            round(x1 / bx, 1), round(y1 / by, 1)]""")

io.open(P, 'w', encoding='utf-8').write(s)
print('step04 已修：in_panel', 'nbox[0] + nbox[2]) / 2.0' in s)
