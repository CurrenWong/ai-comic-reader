# -*- coding: utf-8 -*-
"""印像 v8：框位改用「页面归一化坐标 page_box」统一换算。
  我的格图 = pages.vlm.jsonl 的 panel bbox（页面归一化 0-1000）
  头图坐标 = heads.jsonl / heads_full.jsonl 的 page_box（同样是页面归一化 0-1000）
  → 同一坐标系，按包含关系把 head 分配到格，再换算到格内像素。
诊断同时打印：按"格号(文件名中段)"匹配 vs 按"page_box 包含"匹配 的差异。
"""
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
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy')
hidx = {f: i for i, f in enumerate(hf)}
ident = {e['file']: p for p, v in T['person'].items() for e in v['entries']}
anchors = [(e['file'], p, hidx[e['file']]) for p, v in T['person'].items()
           for e in v['entries'] if e['file'] in hidx]
pool_idx = np.array([a[2] for a in anchors])
pool_name = np.array([a[1] for a in anchors])
FIN = json.load(io.open(os.path.join(OUT, 'final.json'), encoding='utf-8'))


def xywh2xyxy(b):
    x, y, w, h = [float(v) for v in b]
    if w > x and h > y and x < 500:          # 看起来是 x1,y1,x2,y2
        return x, y, w, h
    return x, y, x + w, y + h


# ---------- 载入 head → page_box（页面归一化 0-1000）----------
head_pagebox = {}
for path, key in [('data/heads.jsonl', 'heads'), ('data/tmp/heads_full.jsonl', 'heads')]:
    if not os.path.exists(path):
        continue
    n = 0
    for line in io.open(path, encoding='utf-8'):
        r = json.loads(line)
        pg = r.get('page')
        for hd in r.get(r.get('_k', 'heads')) or []:
            fn = (hd.get('file') or '').split('/')[-1].replace('.jpg', '')
            fn = fn.lstrip('p') if fn.startswith('p') and fn[1:2].isdigit() else fn
            pb = hd.get('page_box')
            if fn and pb and fn not in head_pagebox:
                head_pagebox[(pg, fn)] = xywh2xyxy(pb)
                n += 1
    print('%s → 新增 %d 条 page_box' % (path, n))
print('page_box 总计 %d' % len(head_pagebox))
sample = next(iter(head_pagebox.items()))
print('样例：', sample)

# heads_v4 文件名 → (页, 格号, 头号)
files_v4 = defaultdict(list)
for f in sorted(os.listdir('chars/temp/heads_v4')):
    m = re.match(r'(\d+)_(\d+)_(\d+)\.', f)
    if m:
        files_v4[int(m.group(1))].append((int(m.group(2)), int(m.group(3)), f))


def identity_of(path):
    i = hidx[path]
    s = H @ H[i]
    for j in np.argsort(-s)[:5]:
        if hf[j] == path:
            continue
        if hf[j] in ident:
            return ident[hf[j]], float(s[j]), '直连'
        s2 = H[j] @ H[pool_idx].T
        k = int(np.argmax(s2))
        if float(s2[k]) >= 0.70:
            return pool_name[k], float(s2[k]), '传播'
        return None, float(s2[k]), '弱'
    return None, 0.0, '无'


def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_lab, f_s, f_t = font(20, True), font(14), font(16, True)
stats = Counter()
sheets = []
for r in FIN:
    pg = r['page']
    crops = r['crops']
    meta = [p for p in r['panels_meta'] if p.get('bbox')]
    nrow = (len(crops) + 1) // 2
    sheet = Image.new('RGB', (2 * 720, nrow * 620 + 100), 'white')
    d = ImageDraw.Draw(sheet)
    d.text((10, 10), '%s  p%04d  焦点=%s   ｜ 框=页面归一化 page_box 换算（与格图同一坐标系）'
           % (r['tag'], pg, r['focus']), font=f_lab, fill='black')
    d.text((10, 42), '红框=判为这五人之一；灰框=未定；无框的头图列在格下（表示其坐标落在本格外）',
           font=f_s, fill=(110, 120, 132))
    for pi, crop in enumerate(crops, 1):
        pb = meta[pi - 1].get('bbox')
        rr, cc = (pi - 1) // 2, (pi - 1) % 2
        ox, oy = cc * 720, 100 + rr * 620
        im = Image.open(crop).convert('RGB')
        W0, H0 = im.size
        sc = min(690 / W0, 380 / H0, 1.0)
        im2 = im.resize((max(1, int(W0 * sc)), max(1, int(H0 * sc))))
        W1, H1 = im2.size
        sheet.paste(im2, (ox + 12, oy + 8))
        drawn, outside = [], []
        for (pn_num, hidx_, f) in files_v4.get(pg, []):
            path = 'chars/temp/heads_v4/' + f
            key = (pg, f.replace('.jpg', ''))
            box = head_pagebox.get(key)
            if box is None:
                stats['缺 page_box'] += 1
                continue
            # 该头是否落在本格（页面归一化包含判定，留 1% 容差）
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            in_this = (pb[0] - 10 <= cx <= pb[2] + 10 and pb[1] - 10 <= cy <= pb[3] + 10)
            by_name = (pn_num == pi)
            if by_name != in_this:
                stats['格号与包含不一致'] += 1
            if not in_this:
                if by_name:
                    outside.append(f)
                continue
            # 页面归一化 → 本格归一化 → 像素
            gx0 = (box[0] - pb[0]) / max(1e-6, pb[2] - pb[0]) * W1
            gy0 = (box[1] - pb[1]) / max(1e-6, pb[3] - pb[1]) * H1
            gx1 = (box[2] - pb[0]) / max(1e-6, pb[2] - pb[0]) * W1
            gy1 = (box[3] - pb[1]) / max(1e-6, pb[3] - pb[1]) * H1
            nm, sim, why = identity_of(path)
            stats['已画框' if nm else '未定框'] += 1
            col = (215, 45, 35) if nm else (150, 155, 165)
            d.rectangle([ox + 12 + gx0, oy + 8 + gy0, ox + 12 + gx1, oy + 8 + gy1],
                        outline=col, width=3)
            lbl = '%s %.2f' % (nm or '未定', sim)
            ly = max(oy + 8, oy + 8 + gy0 - 23)
            d.rectangle([ox + 12 + gx0, ly, ox + 12 + gx0 + 10 * len(lbl) + 6, ly + 22],
                        fill=col)
            d.text((ox + 15 + gx0, ly + 1), lbl, font=f_t, fill=(255, 255, 255))
            drawn.append((nm, f, why))
        y = oy + 14 + H1
        d.text((ox + 14, y), '格%d  框 %d 个 ｜ 名字来自文件名中段则 %d 个（%s）'
               % (pi, len(drawn), sum(1 for x in files_v4.get(pg, []) if x[0] == pi),
                  '见格下' if outside else '—'), font=f_s, fill=(30, 50, 90))
        y += 20
        for nm, f, why in drawn[:3]:
            d.text((ox + 14, y), '%s ← %s（%s）' % (nm or '未定', f, why), font=f_s,
                   fill=(110, 120, 132))
            y += 18
        if outside:
            d.text((ox + 14, y), '⚠ 坐标不在本格：%s' % '，'.join(outside[:4]), font=f_s,
                   fill=(190, 60, 40))
            y += 18
        for ln in [x for x in r['lines'] if x['panel'] == pi][:2]:
            d.text((ox + 14, y), '▸ %s：「%s」' % (ln.get('speaker_final') or
                   ln.get('speaker_ref') or '?', (ln['text'] or '')[:24]), font=f_s,
                   fill='black')
            y += 18
    sp = os.path.join(OUT, '%s_v8.jpg' % r['tag'])
    sheet.save(sp, quality=90)
    sheets.append(sp)
    print('%s  %d KB' % (os.path.basename(sp), os.path.getsize(sp) // 1024))

print('\n统计：%s' % dict(stats))
z = os.path.join(OUT, 'P0五页_线框版_v8.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for p in sheets:
        f.write(p, os.path.basename(p))
print('zip %s %d KB' % (z, os.path.getsize(z) // 1024))
