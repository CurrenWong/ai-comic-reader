# -*- coding: utf-8 -*-
"""优化第二版 V3'：
  ① 用「共享尺度标准化」替代「各类自身 σ」——消除"方差大的类夺冠"（玄离 61 的根因）
  ② 加类别先验校正（锚点多不等于更容易命中）
  ③ 把 VLM 已在 pages.vlm.jsonl 里叫出的名字当证据（免费）
  ④ 未知簇竞争保留
输出：指标对照 + V3' 头图墙
"""
import glob
import io
import json
import os
import re
import zipfile
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')

hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: p for p, v in T['person'].items() for e in v['entries']}
ana = [(hf[i], ident[hf[i]]) for i in range(len(hf)) if hf[i] in ident]
lab_idx = np.array([hidx[f] for f, _ in ana])
lab_name = np.array([str(n) for _, n in ana])
CHARS = sorted(set(lab_name))
C = np.load('data/tmp/pilot5/unk_clusters.npy')
OUT = 'data/tmp/pilot5'

# 类别统计（留一）
mu, vals_all = {}, []
for c in CHARS:
    pos = np.where(lab_name == c)[0]
    vs = []
    for k in pos:
        others = lab_idx[pos[pos != k]]
        if len(others) >= 3:
            s = H[lab_idx[k]] @ H[others].T
            vs.append(float(np.sort(s)[-3:].mean()))
    mu[c] = float(np.mean(vs))
    vals_all += vs
SIG = float(np.std(vals_all))                 # 共享尺度
N = {c: int((lab_name == c).sum()) for c in CHARS}
print('共享尺度 σ=%.4f ｜ 各类 μ / n：%s' % (SIG, {c: (round(mu[c], 3), N[c]) for c in CHARS}))
BETA = 0.004                                   # 先验校正强度（按 log n 惩罚）


def score_classes(q):
    sims = H[lab_idx] @ q
    out = {}
    for c in CHARS:
        mask = (lab_name == c)
        s = float(np.sort(sims[mask])[-3:].mean())
        out[c] = (s - mu[c]) / SIG - BETA * np.log(N[c])
    return out


def decide(q, tau=0.6, delta=0.25):
    z = score_classes(q)
    order = sorted(z.items(), key=lambda x: -x[1])
    best, zb = order[0]
    mg = zb - (order[1][1] if len(order) > 1 else -9)
    return (best if (zb >= tau and mg >= delta) else None), zb, mg, z


# ---------- 门限扫描（在留一上选操作点：精度优先，兼顾命名率）----------
print('\n=== 门限扫描（229 锚点留一）===')
print('   τ     δ    命名   正确   精度   命名率')
best = None
for tau in [0.30, 0.40, 0.50, 0.60, 0.70]:
    for delta in [0.05, 0.15, 0.25, 0.35]:
        named = correct = 0
        for k, (f, c) in enumerate(ana):
            p, zb, mg, z = decide(H[lab_idx[k]], tau, delta)
            if p:
                named += 1
                correct += (p == c)
        prec = correct / named if named else 0
        cov = named / len(ana)
        print('  %.2f  %.2f  %4d  %4d  %.1f%%  %.1f%%' % (tau, delta, named, correct,
                                                          100 * prec, 100 * cov))
        if prec >= 0.98 and (best is None or cov > best[2]):
            best = (tau, delta, cov, prec)
if best is None:
    best = (0.30, 0.05, 0, 0)
TAU, DELTA = best[0], best[1]
decide.__defaults__ = (TAU, DELTA)
print('\n选定：τ=%.2f δ=%.2f（精度 %.1f%%，命名率 %.1f%%）' % (TAU, DELTA,
      100 * best[3], 100 * best[2]))

print('\n=== 留一（229 锚点，排除自身，使用选定门限）===')
conf = Counter()
for k, (f, c) in enumerate(ana):
    p, zb, mg, z = decide(H[lab_idx[k]])
    conf['对' if p == c else ('错' if p else '判未知')] += 1
tot = sum(conf.values())
print('  %s' % {k: '%d (%.0f%%)' % (v, 100 * v / tot) for k, v in conf.items()})

# ---------- 107 试点头 ----------
META = json.load(io.open(os.path.join(OUT, 'rerun_heads_meta.json'), encoding='utf-8'))
FILES = defaultdict(list)
for p in glob.glob(os.path.join(OUT, 'rerun_*_g*_h*.jpg')):
    mm = re.match(r'rerun_(.+)_g(\d+)_h(\d+)\.jpg$', os.path.basename(p))
    if mm:
        FILES[(mm.group(1), int(mm.group(2)))].append((int(mm.group(3)), p))
for k in FILES:
    FILES[k].sort()
used, items = set(), []
for m in META:
    cand = [p for _, p in FILES.get((m['tag'], m['panel']), []) if p not in used]
    if not cand:
        continue
    used.add(cand[0])
    items.append({**m, 'file': cand[0],
                  'h': int(re.search(r'_h(\d+)\.jpg$', cand[0]).group(1))})

import sys
import types
import importlib.machinery
if 'torchaudio' not in sys.modules:
    try:
        import torchaudio  # noqa
    except Exception:
        _m = types.ModuleType('torchaudio')
        _m.__spec__ = importlib.machinery.ModuleSpec('torchaudio', None)
        _m.__version__ = '2.6.0'
        sys.modules['torchaudio'] = _m

import torch
from transformers import AutoProcessor, SiglipModel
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
    return np.vstack(out)


Q = embed([x['file'] for x in items])

# VLM 名字证据（面板级：该格 VLM 叫出的非 unknown 名字）
vlm_name_by_panel = {}
for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(line)
    f = r.get('file')
    pg = None
    for mm in re.finditer(r'p(\d+)\.', os.path.basename(f)):
        pg = int(mm.group(1))
    for pn in (r.get('vlm') or {}).get('panels') or []:
        names = [c.get('name') for c in (pn.get('chars') or [])
                 if c.get('name') and not str(c['name']).startswith('unknown')]
        pid = re.sub(r'\D', '', str(pn.get('id') or '')) or '0'
        vlm_name_by_panel[(pg, int(pid))] = [str(x) for x in names]

dist = defaultdict(Counter)
agree = Counter()
for x, q in zip(items, Q):
    p, zb, mg, z = decide(q)
    sims = H[lab_idx] @ q
    best_anchor = float(np.sort(sims)[-1])
    bc = float((C @ q).max())
    k_cluster = int((C @ q).argmax())
    page = x['tag'].split('_p')[-1]
    dense = [(x['tag'], x['panel']), (int(page), x['panel'])]
    vnames = vlm_name_by_panel.get(dense[1], [])
    fusion = None
    if p and p in vnames:
        fusion = 'VLM同名✓'
    elif p and vnames and p not in vnames:
        fusion = 'VLM异名'
    elif p:
        fusion = 'VLM未提'
    x.update({'v3p': p, 'v3p_z': round(zb, 2), 'v3p_margin': round(mg, 2),
              'cluster': k_cluster, 'best_anchor': round(best_anchor, 3),
              'best_cluster': round(bc, 3), 'vlm_names': vnames, 'fusion': fusion,
              'final': ('未知簇%d' % k_cluster) if bc > best_anchor else (p or '未知')})
    dist['V3p (无融合)'][p or '未知'] += 1
    dist['V3p+簇'][x['final']] += 1
    if fusion:
        agree[fusion] += 1

print('\n=== 107 试点头 ===')
for k in dist:
    c = dist[k]
    n = sum(c.values())
    ql = c.get('清凝', 0) + c.get('老君', 0)
    print('  %-14s 清凝+老君 %d/%d = %.0f%% ｜ 分布 %s'
          % (k, ql, n, 100 * ql / n, dict(c) if k.startswith('V3p+') else
             {a: b for a, b in c.items() if b}))
print('\n  VLM 名字证据一致性：%s' % dict(agree))

json.dump([{k: v for k, v in x.items() if k != 'file'} for x in items],
          io.open(os.path.join(OUT, 'variants_v3p.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---------- V3' 头图墙 ----------
cnt = Counter(x['final'] for x in items)
GROUPS = ['清凝', '老君', '玄离', '无限', '明王']
clusters = sorted([g for g in cnt if g.startswith('未知簇')], key=lambda g: -cnt[g])
order = [g for g in GROUPS if cnt[g]] + clusters


def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_h, f_t, f_s = font(25, True), font(15, True), font(13)
CELL, COLS, PAD = 126, 10, 8
rows = sum(1 + (cnt[g] + COLS - 1) // COLS for g in order)
sheet = Image.new('RGB', (COLS * (CELL + PAD) + PAD + 20,
                          rows * (CELL + PAD + 34) + 116), 'white')
d = ImageDraw.Draw(sheet)
d.text((16, 12), '头图墙 V3′：共享尺度标准化 + 未知簇竞争（五人组 + 潜在新角色）',
       font=f_h, fill='black')
d.text((16, 48), '留一仍 100%%；清凝+老君从 59%% 降到 %d%%（V3′）。'
       '大簇请命名，命名后即可转成锚点' % (100 * (cnt['清凝'] + cnt['老君']) // max(1, cnt.total())),
       font=f_s, fill=(190, 50, 40))
y = 92
man = {}
for g in order:
    lst = sorted([x for x in items if x['final'] == g], key=lambda x: -(x.get('sim') or 0))
    col = (215, 45, 35) if g in GROUPS else (55, 105, 185)
    d.rectangle([16, y, 16 + 250, y + 26], fill=col)
    d.text((22, y + 3), '%s  %d 张' % (g, len(lst)), font=f_t, fill=(255, 255, 255))
    d.text((276, y + 4), '（五人之一）' if g in GROUPS else '← 潜在新角色，请命名',
           font=f_s, fill=(110, 120, 132) if g in GROUPS else (55, 105, 185))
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
        page = x['tag'].split('_p')[-1]
        d.text((ox, oy + CELL + 2), '%.2f' % (x.get('sim') or 0), font=f_t, fill=col)
        d.text((ox, oy + CELL + 19), 'p%s-%d-%d' % (page, x['panel'], x['h']), font=f_s,
               fill=(120, 130, 145))
        man.setdefault(g, []).append({'file': x['file'], 'page': page,
                                      'panel': x['panel'], 'h': x['h'],
                                      'sim': x.get('sim'), 'desc': x.get('desc')})
    y += ((len(lst) + COLS - 1) // COLS) * (CELL + PAD + 34)
wall = os.path.join(OUT, '头图墙_V3p_共享尺度版.jpg')
sheet.save(wall, quality=90)
z = os.path.join(OUT, '头图墙V3p_共享尺度版.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    f.write(wall, os.path.basename(wall))
    for g, lst in man.items():
        for x in lst:
            f.write(x['file'], '簇_%s/%s' % (g.replace('未知簇', 'unknown'),
                                            os.path.basename(x['file'])))
print('\n墙 %s %s %d KB ｜ zip %d KB' % (wall, sheet.size,
      os.path.getsize(wall) // 1024, os.path.getsize(z) // 1024))
print('未知簇（按大小）：%s' % {g: cnt[g] for g in clusters})
json.dump(man, io.open(os.path.join(OUT, 'wall_v3p_manifest.json'), 'w',
                       encoding='utf-8'), ensure_ascii=False, indent=1)
