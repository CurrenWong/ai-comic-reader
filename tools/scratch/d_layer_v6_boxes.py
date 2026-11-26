# -*- coding: utf-8 -*-
"""印像 v6：回到「在格图上画线框」。
框 = heads_v4 紧裁剪头图的位置（坐标来自 data/heads.jsonl / head_bbox.json）
身份 = SigLIP 全库检索+标签传播（域一致那套）
这样两个都可靠：位置有据、身份域一致。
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

# ---------- 1. 读坐标存档 ----------
print('=== data/heads.jsonl 结构 ===')
bbox_by_key = {}
rec0 = None
if os.path.exists('data/heads.jsonl'):
    for line in io.open('data/heads.jsonl', encoding='utf-8'):
        r = json.loads(line)
        if rec0 is None:
            rec0 = r
            print('  keys:', list(r))
            print('  heads[0]:', json.dumps((r.get('heads') or [{}])[0], ensure_ascii=False)[:220])
        pg = r.get('page')
        for i, hd in enumerate(r.get('heads') or [], 1):
            key = (pg, r.get('panel'), i)
            bbox_by_key[key] = hd.get('bbox')
            bbox_by_key[(pg, r.get('panel'), i, hd.get('file'))] = hd.get('bbox')
print('  heads.jsonl 记录 key 数：%d' % len(bbox_by_key))

if os.path.exists('data/head_bbox.json'):
    hb = json.load(io.open('data/head_bbox.json', encoding='utf-8'))
    print('\n=== data/head_bbox.json ===')
    print('  类型 %s，条数 %d' % (type(hb).__name__, len(hb)))
    k0 = next(iter(hb))
    print('  样例 key:', k0, '→', str(hb[k0])[:160])

if os.path.exists('data/heads_full.jsonl'):
    r = json.loads(next(iter(io.open('data/heads_full.jsonl', encoding='utf-8'))))
    print('\n=== data/heads_full.jsonl 首条 keys ===', list(r))
    print('  heads[0]:', json.dumps((r.get('heads') or [{}])[0], ensure_ascii=False)[:200])


def find_bbox(page, panel, idx, path):
    for k in [(page, panel, idx), (page, panel, idx, os.path.basename(path))]:
        if k in bbox_by_key:
            return bbox_by_key[k]
    return None


# ---------- 2. 身份（域一致）----------
def identity_of(path):
    i = hidx[path]
    s = H @ H[i]
    order = np.argsort(-s)
    for j in order[:5]:
        if hf[j] == path:
            continue
        nn = hf[j]
        if nn in ident:
            return ident[nn], float(s[j]), '直连'
        s2 = H[j] @ pool_idx.T
        k = int(np.argmax(s2))
        if float(s2[k]) >= 0.70:
            return pool_name[k], float(s2[k]), '传播'
        return None, float(s2[k]), '弱'
    return None, 0.0, '无'


# ---------- 3. 画印像 ----------
def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_lab, f_s, f_t = font(21, True), font(14), font(16, True)


def to_xyxy(b):
    if not b or len(b) != 4:
        return None
    a, c, d, e = [float(x) for x in b]
    if d > c and e > d and c >= a:
        return (a, c, d, e)          # x1,y1,x2,y2
    return (a, c, a + d, c + e)      # x,y,w,h


sheets = []
stats = Counter()
missing = Counter()
for r in FIN:
    pg = r['page']
    crops = r['crops']
    meta = [p for p in r['panels_meta'] if p.get('bbox')]
    sheet = Image.new('RGB', (2 * 740, ((len(crops) + 1) // 2) * 580 + 92), 'white')
    d = ImageDraw.Draw(sheet)
    d.text((10, 10), '%s  p%04d  焦点=%s  ｜ 框=heads_v4 头图位置，标签=域一致检索出的身份'
           % (r['tag'], pg, r['focus']), font=f_lab, fill='black')
    d.text((10, 42), '红框=识别到这五人之一；灰框=未定/其他。框上标签「名字 相似度」，'
           '框下小字=证据；图下台词=VLM 指派的说话人（对照）', font=f_s, fill=(110, 120, 132))
    for pi, crop in enumerate(crops, 1):
        rr, cc = (pi - 1) // 2, (pi - 1) % 2
        ox, oy = cc * 740, 92 + rr * 580
        im = Image.open(crop).convert('RGB')
        W0, H0 = im.size
        pb = to_xyxy(meta[pi - 1].get('bbox')) if pi - 1 < len(meta) else None
        drawn = 0
        for f in sorted(os.listdir('chars/temp/heads_v4')):
            m = re.match(r'(\d+)_(\d+)_(\d+)\.', f)
            if not m or int(m.group(1)) != pg or int(m.group(2)) != pi:
                continue
            path = 'chars/temp/heads_v4/' + f
            bb = find_bbox(pg, pi, int(m.group(3)), f)
            if not bb or not pb:
                missing['无坐标'] += 1
                continue
            b = to_xyxy(bb)
            # 页归一化(0-1000) → 本格归一化 → 格裁图像素
            px0, py0, px1, py1 = pb
            gx0 = (b[0] - px0) / max(1e-6, px1 - px0) * W0
            gy0 = (b[1] - py0) / max(1e-6, py1 - py0) * H0
            gx1 = (b[2] - px0) / max(1e-6, px1 - px0) * W0
            gy1 = (b[3] - py0) / max(1e-6, py1 - py0) * H0
            nm, sim, why = identity_of(path)
            stats['已标' if nm else '未定'] += 1
            col = (215, 45, 35) if nm else (150, 155, 165)
            d.rectangle([ox + 12 + max(0, gx0), oy + 8 + max(0, gy0),
                         ox + 12 + min(W0, gx1), oy + 8 + min(H0, gy1)], outline=col,
                        width=3)
            lbl = '%s %.2f' % (nm or '未定', sim)
            tw = 10 * len(lbl)
            d.rectangle([ox + 12 + max(0, gx0), oy + 8 + max(0, gy0) - 22,
                         ox + 12 + max(0, gx0) + tw, oy + 8 + max(0, gy0) + 2], fill=col)
            d.text((ox + 16 + max(0, gx0), oy + 8 + max(0, gy0) - 21), lbl,
                   font=f_t, fill=(255, 255, 255))
            drawn += 1
        sc = min((740 - 30) / W0, (580 - 200) / H0, 1.0)
        im2 = im.resize((int(W0 * sc), int(H0 * sc))) if sc < 1 else im
        # 重新按缩放比例画（简化：直接把整格图贴到上方，再在其上重画）
        sheet.paste(Image.new('RGB', im2.size, 'white'), (ox + 12, oy + 8))
        sheet.paste(im2, (ox + 12, oy + 8))
        W1, H1 = im2.size
        for f in sorted(os.listdir('chars/temp/heads_v4')):
            m = re.match(r'(\d+)_(\d+)_(\d+)\.', f)
            if not m or int(m.group(1)) != pg or int(m.group(2)) != pi:
                continue
            path = 'chars/temp/heads_v4/' + f
            bb = find_bbox(pg, pi, int(m.group(3)), f)
            if not bb or not pb:
                continue
            b = to_xyxy(bb)
            px0, py0, px1, py1 = pb
            gx0 = (b[0] - px0) / max(1e-6, px1 - px0) * W1
            gy0 = (b[1] - py0) / max(1e-6, py1 - py0) * H1
            gx1 = (b[2] - px0) / max(1e-6, px1 - px0) * W1
            gy1 = (b[3] - py0) / max(1e-6, py1 - py0) * H1
            nm, sim, why = identity_of(path)
            col = (215, 45, 35) if nm else (150, 155, 165)
            d.rectangle([ox + 12 + gx0, oy + 8 + gy0, ox + 12 + gx1, oy + 8 + gy1],
                        outline=col, width=3)
            lbl = '%s %.2f' % (nm or '未定', sim)
            d.rectangle([ox + 12 + gx0, max(oy + 8, oy + 8 + gy0 - 22),
                         ox + 12 + gx0 + 9 * len(lbl), oy + 8 + gy0 + 2], fill=col)
            d.text((ox + 15 + gx0, max(oy + 9, oy + 8 + gy0 - 21)), lbl, font=f_t,
                   fill=(255, 255, 255))
        y = oy + 12 + H1
        d.text((ox + 14, y), '格%d 头图 %d 张（框=%d）' % (pi, drawn, drawn), font=f_s,
               fill=(30, 50, 90))
        y += 20
        for ln in [x for x in r['lines'] if x['panel'] == pi][:3]:
            d.text((ox + 14, y), '▸ %s：「%s」' % (ln.get('speaker_final') or
                   ln.get('speaker_ref') or '?', (ln['text'] or '')[:26]), font=f_s,
                   fill='black')
            y += 19
    sp = os.path.join(OUT, '%s_v6.jpg' % r['tag'])
    sheet.save(sp, quality=90)
    sheets.append(sp)
    print('%s  %d KB' % (os.path.basename(sp), os.path.getsize(sp) // 1024))

print('\n=== 统计 ===', dict(stats), dict(missing))
z = os.path.join(OUT, 'P0五页_线框版_v6.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for p in sheets:
        f.write(p, os.path.basename(p))
print('zip %s %d KB' % (z, os.path.getsize(z) // 1024))
