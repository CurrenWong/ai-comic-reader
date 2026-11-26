# -*- coding: utf-8 -*-
"""印像 v7：格图上画线框 + 框边标身份（坐标用 heads.jsonl 的 bbox_in_panel，身份用域一致检索）。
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

# ---------- 坐标：heads.jsonl 的 bbox_in_panel ----------
boxmap, descmap = {}, {}
for line in io.open('data/heads.jsonl', encoding='utf-8'):
    r = json.loads(line)
    pg, pn = r.get('page'), r.get('panel')
    for hd in r.get('heads') or []:
        i = hd.get('i')
        b = hd.get('bbox_in_panel')
        if i is None or not b:
            continue
        boxmap[(pg, pn, i)] = b
        descmap[(pg, pn, i)] = hd.get('desc') or ''
        fn = (hd.get('file') or '').split('/')[-1].replace('.jpg', '').lstrip('p')
        if fn:
            boxmap[fn] = b                 # 按文件名匹配（heads_v4 用同一套编号）
            descmap[fn] = hd.get('desc') or ''
print('坐标条目 %d（含按文件名的键）' % len(boxmap))

# 第二坐标源：heads_full.jsonl（heads_v4 很可能出自这一批）
if os.path.exists('data/tmp/heads_full.jsonl'):
    add = 0
    for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
        r = json.loads(line)
        pg2, pn2 = r.get('page'), r.get('panel')
        for hd in r.get('heads') or []:
            i2 = hd.get('i')
            b2 = hd.get('bbox_in_panel') or hd.get('bbox')
            if i2 is None or not b2:
                continue
            fn2 = (hd.get('file') or '').split('/')[-1].replace('.jpg', '').lstrip('p')
            if fn2 and fn2 not in boxmap:
                boxmap[fn2] = b2
                add += 1
            if (pg2, pn2, i2) not in boxmap:
                boxmap[(pg2, pn2, i2)] = b2
    print('heads_full.jsonl 补入 %d 条，总计 %d' % (add, len(boxmap)))


def identity_of(path):
    i = hidx[path]
    s = H @ H[i]
    order = np.argsort(-s)
    for j in order[:5]:
        if hf[j] == path:
            continue
        nn = hf[j]
        if nn in ident:
            return ident[nn], float(s[j]), '直连 ' + os.path.basename(nn)
        s2 = H[j] @ H[pool_idx].T
        k = int(np.argmax(s2))
        if float(s2[k]) >= 0.70:
            return pool_name[k], float(s2[k]), '传播 ' + os.path.basename(nn)
        return None, float(s2[k]), '弱 ' + os.path.basename(nn)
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
    nrow = (len(crops) + 1) // 2
    sheet = Image.new('RGB', (2 * 720, nrow * 620 + 96), 'white')
    d = ImageDraw.Draw(sheet)
    d.text((10, 10), '%s  p%04d  焦点=%s   ｜ 线框=heads_v4 头图位置，标签=域一致检索出的身份(相似度)'
           % (r['tag'], pg, r['focus']), font=f_lab, fill='black')
    d.text((10, 40), '红框=判为这五人之一；灰框=未定。框下：证据；每格下方台词=VLM 指派的说话人（对照）',
           font=f_s, fill=(110, 120, 132))
    for pi, crop in enumerate(crops, 1):
        rr, cc = (pi - 1) // 2, (pi - 1) % 2
        ox, oy = cc * 720, 96 + rr * 620
        im = Image.open(crop).convert('RGB')
        W0, H0 = im.size
        maxw, maxh = 690, 380
        sc = min(maxw / W0, maxh / H0, 1.0)
        im2 = im.resize((max(1, int(W0 * sc)), max(1, int(H0 * sc))))
        W1, H1 = im2.size
        sheet.paste(im2, (ox + 12, oy + 8))
        heads_here = []
        for f in sorted(os.listdir('chars/temp/heads_v4')):
            m = re.match(r'(\d+)_(\d+)_(\d+)\.', f)
            if not m or int(m.group(1)) != pg or int(m.group(2)) != pi:
                continue
            idx = int(m.group(3))
            path = 'chars/temp/heads_v4/' + f
            b = boxmap.get(f.replace('.jpg', '')) or boxmap.get((pg, pi, idx))
            if not b:
                stats['无坐标'] += 1
                heads_here.append((None, path, None, None))
                continue
            x0, y0, x1, y1 = b
            gx0, gy0 = x0 / 1000 * W1, y0 / 1000 * H1
            gx1, gy1 = x1 / 1000 * W1, y1 / 1000 * H1
            nm, sim, why = identity_of(path)
            stats['已标' if nm else '未定'] += 1
            col = (215, 45, 35) if nm else (150, 155, 165)
            d.rectangle([ox + 12 + gx0, oy + 8 + gy0, ox + 12 + gx1, oy + 8 + gy1],
                        outline=col, width=3)
            lbl = '%s %.2f' % (nm or '未定', sim)
            tw = 10 * len(lbl) + 4
            ly = max(oy + 8, oy + 8 + gy0 - 23)
            d.rectangle([ox + 12 + gx0, ly, ox + 12 + gx0 + tw, ly + 22], fill=col)
            d.text((ox + 15 + gx0, ly + 1), lbl, font=f_t, fill=(255, 255, 255))
            heads_here.append((nm, path, b, why))
        y = oy + 14 + H1
        d.text((ox + 14, y), '格%d  头图 %d 张' % (pi, len(heads_here)), font=f_s,
               fill=(30, 50, 90))
        y += 21
        for nm, path, b, why in heads_here[:4]:
            d.text((ox + 14, y), '%s ← %s' % (nm or '未定', (why or '无坐标')[:34]),
                   font=f_s, fill=(110, 120, 132))
            y += 18
        for ln in [x for x in r['lines'] if x['panel'] == pi][:3]:
            d.text((ox + 14, y), '▸ %s：「%s」' % (ln.get('speaker_final') or
                   ln.get('speaker_ref') or '?', (ln['text'] or '')[:24]), font=f_s,
                   fill='black')
            y += 18
    sp = os.path.join(OUT, '%s_v7.jpg' % r['tag'])
    sheet.save(sp, quality=90)
    sheets.append(sp)
    print('%s  %d KB' % (os.path.basename(sp), os.path.getsize(sp) // 1024))

print('\n统计：%s' % dict(stats))
z = os.path.join(OUT, 'P0五页_线框版_v7.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for p in sheets:
        f.write(p, os.path.basename(p))
print('zip %s %d KB' % (z, os.path.getsize(z) // 1024))
