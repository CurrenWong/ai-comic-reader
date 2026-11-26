# -*- coding: utf-8 -*-
"""YOLO 切头（原管线）→ 画框 + 身份 + 头图墙。
   框坐标：原脚本记录的 bbox 是「×3 格图」像素 → 除以 3 回到格图；再按 panels.jsonl 的格 bbox 还原到页。
   身份：R2 规则（类内 top3 均值 + 类内μ/共享σ，z≥0.30）——同域验证 92% 对 / 0% 进簇 / 0 串角色；
         只有 R2 否掉的才归未知簇。
"""
import io
import json
import os
import sys
import types
import importlib.machinery
import zipfile
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
if 'torchaudio' not in sys.modules:
    try:
        import torchaudio  # noqa
    except Exception:
        _m = types.ModuleType('torchaudio')
        _m.__spec__ = importlib.machinery.ModuleSpec('torchaudio', None)
        _m.__version__ = '2.6.0'
        sys.modules['torchaudio'] = _m

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from transformers import AutoProcessor, SiglipModel

PAGES = [48, 236, 718, 875, 957]
OUT = 'data/tmp/pilot5'
REC = [json.loads(l) for l in io.open('data/tmp/pilot5_heads_yolo.jsonl',
                                     encoding='utf-8') if l.strip()]
rows = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8') if l.strip()]
pan = {}
for r in rows:
    if int(r['page']) in PAGES:
        pan[int(r['page'])] = r

# ---------- 身份（R2）----------
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
CL = np.load(os.path.join(OUT, 'unk_clusters.npy'))
CHARS = sorted(set(ident.values()))
ana = [(f, ident[f], hidx[f]) for f in hf if f in ident]
lab_idx = np.array([i for _, _, i in ana])
lab_name = np.array([n for _, n, _ in ana])
mus, pool = {}, []
for c in CHARS:
    pos = np.where(lab_name == c)[0]
    vs = []
    for k in pos:
        others = lab_idx[pos[pos != k]]
        if len(others) >= 3:
            s = H[lab_idx[k]] @ H[others].T
            vs.append(float(np.sort(s)[-3:].mean()))
    mus[c] = float(np.mean(vs))
    pool += vs
SIG = float(np.std(pool))
print('类内 μ=%s  σ=%.4f' % ({c: round(mus[c], 3) for c in CHARS}, SIG))

proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
model = SiglipModel.from_pretrained('google/siglip-base-patch16-224')
model.eval()


def embed(paths):
    out = []
    for i in range(0, len(paths), 16):
        ims = [Image.open(p).convert('RGB') for p in paths[i:i + 16]]
        inp = proc(images=ims, return_tensors='pt')
        with torch.no_grad():
            v = model.get_image_features(**inp)
            if not torch.is_tensor(v):
                v = v.pooler_output
        v = v / v.norm(dim=-1, keepdim=True)
        out.append(v.numpy().astype('float32'))
    return np.vstack(out) if out else np.zeros((0, 768), 'float32')


heads = []
for r in REC:
    for h in r['heads']:
        if h.get('file'):
            h = dict(h)
            h['page'] = int(r['page'])
            h['panel'] = r['panel']
            h['key'] = r['key']
            heads.append(h)
print('总头数 %d' % len(heads))
Q = embed([h['file'] for h in heads])
for h, q in zip(heads, Q):
    s = H[lab_idx] @ q
    z = {c: (float(np.sort(s[lab_name == c])[-3:].mean()) - mus[c]) / SIG for c in CHARS}
    b = max(z, key=z.get)
    h['z_known'] = round(z[b], 2)
    if z[b] >= 0.30:
        h['final'], h['why'] = b, '已知 z=%.2f' % z[b]
    else:
        h['final'] = '未知簇%d' % int((CL @ q).argmax())
        h['why'] = '新角色（已知侧最高 %.2f）' % z[b]
cnt = Counter(h['final'] for h in heads)
print('已知：%s' % {c: cnt.get(c, 0) for c in CHARS})
cl = sorted([g for g in cnt if g.startswith('未知簇')], key=lambda g: -cnt[g])
print('未知簇 %d 个：%s' % (len(cl), {g: cnt[g] for g in cl[:8]}))

# 与真值表对照（这 5 页标了 6 个已知头）
lab_here = {os.path.basename(f): v for f, v in ident.items()
            if any(os.path.basename(f).startswith('%04d_' % p) for p in PAGES)}
print('\n真值表在这 5 页标注的头：%d 个' % len(lab_here))
hit = 0
for h in heads:
    bn = os.path.basename(h['file'])
    if bn in lab_here:
        ok = (h['final'] == lab_here[bn])
        hit += ok
        print('   %-14s 真值=%-4s 判=%-8s %s' % (bn, lab_here[bn], h['final'], '✓' if ok else '✗'))

# ---------- 画框 ----------
def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_t, f_l, f_h = font(22, True), font(15, True), font(26, True)
COL = {'清凝': (30, 100, 220), '老君': (200, 40, 40), '无限': (20, 150, 90),
       '玄离': (130, 60, 190), '明王': (200, 130, 0)}
sheets = []
for pg in PAGES:
    r = pan.get(pg)
    if not r:
        continue
    im = Image.open(r['file']).convert('RGB')
    W, Hp = im.size
    pnl = [p for p in r['panels'] if p.get('bbox')]
    strips = []
    for p in pnl:
        x, y, w, h = p['bbox']
        box = (int(x / 1000 * W), int(y / 1000 * Hp), int((x + w) / 1000 * W),
               int((y + h) / 1000 * Hp))
        crop = im.crop(box).convert('RGB')
        S = 2
        crop = crop.resize((crop.size[0] * S, crop.size[1] * S), Image.LANCZOS)
        d = ImageDraw.Draw(crop)
        for hd in heads:
            if hd['page'] != pg or hd['panel'] != p.get('id'):
                continue
            a, b2, c, dd = [float(v) / 3 * S for v in hd['bbox']]
            col = COL.get(hd['final'], (120, 130, 145))
            d.rectangle([a, b2, c, dd], outline=col, width=3)
            tag = '%s %s' % (hd['final'], hd['z_known'])
            d.rectangle([a, max(0, b2 - 20), a + 9 * len(tag) + 6, max(20, b2)], fill=col)
            d.text((a + 3, max(0, b2 - 19)), tag, font=f_l, fill=(255, 255, 255))
        strips.append((p.get('id'), crop))
    gap, Wmax = 8, max(c.size[0] for _, c in strips)
    sheet = Image.new('RGB', (Wmax + 16, sum(c.size[1] + gap for _, c in strips) + 46),
                      (250, 250, 252))
    ds = ImageDraw.Draw(sheet)
    ds.text((8, 8), 'p%04d（YOLO 原管线切头 + R2 判身份）红=已知 / 灰=未知簇'
            % pg, font=f_t, fill='black')
    yy = 40
    for pid, c in strips:
        sheet.paste(c, (8, yy))
        yy += c.size[1] + gap
    p = os.path.join(OUT, 'p%04d_框版_YOLO.jpg' % pg)
    sheet.save(p, quality=88)
    sheets.append(p)
    print('  -> %s %s' % (p, sheet.size))

# ---------- 头图墙 ----------
order = [c for c in CHARS if cnt.get(c)] + cl
CELL, COLS, PAD = 124, 10, 8
grp = {g: sorted([h for h in heads if h['final'] == g], key=lambda x: -(x['z_known'] or 0))
       for g in order}
rows_n = sum((len(v) + COLS - 1) // COLS for v in grp.values() if v)
wall = Image.new('RGB', (COLS * (CELL + PAD) + PAD + 20, rows_n * (CELL + PAD + 34) + 118),
                 'white')
dw = ImageDraw.Draw(wall)
dw.text((16, 12), '头图墙（YOLO 原管线切头 = heads_v4 同法）', font=f_h, fill='black')
dw.text((16, 48), '5 页 26 格；YOLO 45 候选 → VLM 认可 33 个（原跑同页 35 个，文件名序列 24/26 格一致）',
        font=font(15), fill=(110, 120, 132))
dw.text((16, 72), '已知：%s ｜ 未知簇 %d 个（请命名大簇）'
        % ('，'.join('%s %d' % (c, cnt.get(c, 0)) for c in CHARS), len(cl)),
        font=font(15), fill=(190, 50, 40))
y = 104
man = {}
for g in order:
    lst = grp.get(g) or []
    if not lst:
        continue
    col = COL.get(g, (55, 105, 185))
    dw.rectangle([16, y, 300, y + 26], fill=col)
    dw.text((22, y + 3), '%s  %d 张' % (g, len(lst)), font=f_t, fill=(255, 255, 255))
    dw.text((310, y + 4), '（已知角色）' if g in CHARS else '← 潜在新角色，请命名',
            font=font(15), fill=(110, 120, 132))
    y += 34
    for i, h in enumerate(lst):
        rr, cc = divmod(i, COLS)
        ox, oy = 20 + cc * (CELL + PAD), y + rr * (CELL + PAD + 34)
        try:
            im2 = Image.open(h['file']).convert('RGB')
            s2 = CELL / max(im2.size)
            wall.paste(im2.resize((max(1, int(im2.size[0] * s2)),
                                   max(1, int(im2.size[1] * s2)))), (ox, oy))
        except Exception:
            continue
        dw.rectangle([ox - 1, oy - 1, ox + CELL, oy + CELL], outline=col, width=2)
        dw.text((ox, oy + CELL + 2), '%s p%d-%s' % (h['z_known'], h['page'], h['panel']),
                font=f_l, fill=col)
        dw.text((ox, oy + CELL + 19), (h.get('desc') or h['why'])[:22], font=font(12),
                fill=(120, 130, 145))
        man.setdefault(g, []).append({k: h[k] for k in ('file', 'page', 'panel', 'z_known',
                                                        'why', 'desc', 'score')})
    y += ((len(lst) + COLS - 1) // COLS) * (CELL + PAD + 34)
wp = os.path.join(OUT, '头图墙_YOLO原管线.jpg')
wall.save(wp, quality=90)
zp = os.path.join(OUT, 'YOLO原管线_框版+头图墙+单张.zip')
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
    for s in sheets:
        z.write(s, os.path.basename(s))
    z.write(wp, os.path.basename(wp))
    for g, lst in man.items():
        for x in lst:
            z.write(x['file'], '头图单张/%s/%s' % (g, os.path.basename(x['file'])))
print('\n墙 %s %s %dKB ｜ zip %dKB' % (wp, wall.size, os.path.getsize(wp) // 1024,
                                      os.path.getsize(zp) // 1024))
json.dump(man, io.open(os.path.join(OUT, 'wall_yolo_manifest.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
json.dump(heads, io.open(os.path.join(OUT, 'pilot5_yolo_heads_scored.json'), 'w',
                         encoding='utf-8'), ensure_ascii=False, indent=1)
