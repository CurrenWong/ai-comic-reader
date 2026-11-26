# -*- coding: utf-8 -*-
"""按验证出的最优架构重出墙：R2 先认已知（top3均值+类内μ/共享σ，z≥0.30），
   只有被 R2 否掉的才归簇命名。用 V5 整页同管线检测的头（v5_items.json）。
"""
import io
import json
import os
import re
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

OUT = 'data/tmp/pilot5'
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
TAU = 0.30
print('类内 μ：%s ｜ 共享 σ=%.4f ｜ 门限 z≥%.2f' % (
    {c: round(mus[c], 3) for c in CHARS}, SIG, TAU))

V5 = json.load(io.open(os.path.join(OUT, 'v5_items.json'), encoding='utf-8'))
REC = [x for x in V5 if not x.get('is_text')]
print('V5 检出 %d 个（剔文字后 %d）' % (len(V5), len(REC)))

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


Q = embed([x['file'] for x in REC])
for x, q in zip(REC, Q):
    s = H[lab_idx] @ q
    z = {}
    for c in CHARS:
        mask = (lab_name == c)
        z[c] = (float(np.sort(s[mask])[-3:].mean()) - mus[c]) / SIG
    best = max(z, key=z.get)
    x['z_known'] = round(z[best], 2)
    if z[best] >= TAU:
        x['final'] = best
        x['why'] = '已知 z=%.2f' % z[best]
    else:
        sc = CL @ q
        k = int(sc.argmax())
        x['final'] = '未知簇%d' % k
        x['why'] = '新角色(已知侧最高仅 %.2f)' % z[best]

cnt = Counter(x['final'] for x in REC)
print('\n=== 新架构结果 ===')
print('  已知：%s' % {c: cnt.get(c, 0) for c in CHARS})
cl = sorted([g for g in cnt if g.startswith('未知簇')], key=lambda g: -cnt[g])
print('  未知簇 %d 个：%s' % (len(cl), {g: cnt[g] for g in cl[:10]}))
print('  文字框剔除 %d 个' % (len(V5) - len(REC)))


def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_h, f_t, f_s = font(25, True), font(15, True), font(13)
order = [c for c in CHARS if cnt.get(c)] + cl
CELL, COLS, PAD = 124, 10, 8
grp = {g: sorted([x for x in REC if x['final'] == g], key=lambda x: -(x.get('z_known') or 0))
       for g in order}
rows = sum(1 + (len(v) + COLS - 1) // COLS for v in grp.values() if v)
sheet = Image.new('RGB', (COLS * (CELL + PAD) + PAD + 20,
                          rows * (CELL + PAD + 34) + 124), 'white')
d = ImageDraw.Draw(sheet)
d.text((16, 12), '头图墙 V6：先用验证过的规则认已知，剩下的才归簇（不再把已知吸进簇）',
       font=f_h, fill='black')
d.text((16, 48), '规则 R2：类内 top3 均值 + 类内μ/共享σ 标准化，z≥0.30 才认；'
       '该规则在同域验证集上 92% 对、0% 进簇、0 串角色', font=f_s, fill=(110, 120, 132))
d.text((16, 70), '已知：%s ｜ 未知簇 %d 个（请命名大簇）'
       % ('，'.join('%s %d' % (c, cnt.get(c, 0)) for c in CHARS), len(cl)), font=f_s,
       fill=(190, 50, 40))
y = 104
man = {}
for g in order:
    lst = grp.get(g) or []
    if not lst:
        continue
    col = (215, 45, 35) if g in CHARS else (55, 105, 185)
    d.rectangle([16, y, 16 + 268, y + 26], fill=col)
    d.text((22, y + 3), '%s  %d 张' % (g, len(lst)), font=f_t, fill=(255, 255, 255))
    d.text((292, y + 4), '（五人之一）' if g in CHARS else '← 潜在新角色，请命名',
           font=f_s, fill=(110, 120, 132))
    y += 34
    for i, x in enumerate(lst):
        r, c = divmod(i, COLS)
        ox, oy = 20 + c * (CELL + PAD), y + r * (CELL + PAD + 34)
        try:
            im = Image.open(x['file']).convert('RGB')
            s = CELL / max(im.size)
            sheet.paste(im.resize((max(1, int(im.size[0] * s)),
                                   max(1, int(im.size[1] * s)))), (ox, oy))
        except Exception:
            continue
        d.rectangle([ox - 1, oy - 1, ox + CELL, oy + CELL], outline=col, width=2)
        d.text((ox, oy + CELL + 2), '%s p%d-%d' % (x.get('z_known'), x['page'], x['h']),
               font=f_t, fill=col)
        d.text((ox, oy + CELL + 19), (x.get('why') or '')[:22], font=f_s,
               fill=(120, 130, 145))
        man.setdefault(g, []).append({'file': x['file'], 'page': x['page'], 'h': x['h'],
                                      'z': x.get('z_known'), 'why': x.get('why'),
                                      'desc': x.get('desc')})
    y += ((len(lst) + COLS - 1) // COLS) * (CELL + PAD + 34)
wall = os.path.join(OUT, '头图墙_V6_先认已知再归簇.jpg')
sheet.save(wall, quality=90)
z = os.path.join(OUT, '头图墙V6.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    f.write(wall, os.path.basename(wall))
    for g, lst in man.items():
        for x in lst:
            f.write(x['file'], '%s/%s' % (g.replace('未知簇', 'unknown'),
                                          os.path.basename(x['file'])))
print('\n墙 %s %s %d KB ｜ zip %d KB' % (wall, sheet.size,
      os.path.getsize(wall) // 1024, os.path.getsize(z) // 1024))
json.dump(man, io.open(os.path.join(OUT, 'wall_v6_manifest.json'), 'w',
                       encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump([{k: v for k, v in x.items() if k != 'size'} for x in REC],
          io.open(os.path.join(OUT, 'v6_items.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
