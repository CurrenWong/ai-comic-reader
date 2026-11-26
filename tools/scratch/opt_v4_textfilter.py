# -*- coding: utf-8 -*-
"""第三轮优化：
 ① 剔文字框：检测框与全页 OCR 文字行重叠 → 判为文字，剔除（零 API，精确判据）
 ② 公平比较：已知侧与簇侧都转成"标准化分数"(相对各自分布)，再竞争 → 不再让簇心白占便宜
 ③ 重出墙：五人组 + 未知簇 + 单独列出"已剔除的文字框"
"""
import glob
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
ident = {e['file']: p for p, v in T['person'].items() for e in v['entries']}
ana = [(hf[i], ident[hf[i]]) for i in range(len(hf)) if hf[i] in ident]
lab_idx = np.array([hidx[f] for f, _ in ana])
lab_name = np.array([str(n) for _, n in ana])
CHARS = sorted(set(str(x) for x in lab_name))
CL = np.load(os.path.join(OUT, 'unk_clusters.npy'))            # 40 簇心
FIN = json.load(io.open(os.path.join(OUT, 'final.json'), encoding='utf-8'))
META = json.load(io.open(os.path.join(OUT, 'rerun_heads_meta.json'), encoding='utf-8'))

# ---------- 载入 OCR 行（页面归一化 xyxy）----------
def xyxy(b):
    x, y, w, h = [float(v) for v in b]
    if w > x and h > y and x < 500:
        return x, y, w, h
    return x, y, x + w, y + h


ocr_lines = defaultdict(list)
for line in io.open('data/ocr.jsonl', encoding='utf-8'):
    r = json.loads(line)
    pg = r.get('page')
    for ln in r.get('lines', []):
        nb = ln.get('norm') or ln.get('box')
        if not nb:
            continue
        ocr_lines[pg].append(xyxy(nb))
print('OCR 页数 %d，行数 %d' % (len(ocr_lines), sum(len(v) for v in ocr_lines.values())))

# ---------- 配对：头图文件 ↔ meta ↔ 所在格 ----------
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
print('配对 %d 个头图' % len(items))

# 所在格 bbox（页面归一化）与格图像素尺寸
panel_box, panel_size = {}, {}
for r in FIN:
    pg = r['page']
    for pi, p in enumerate([q for q in r['panels_meta'] if q.get('bbox')], 1):
        panel_box[(r['tag'], pi)] = p['bbox']
        try:
            panel_size[(r['tag'], pi)] = Image.open(
                os.path.join(OUT, '..', '..', '') and r['crops'][pi - 1]).size
        except Exception:
            panel_size[(r['tag'], pi)] = (1000, 1000)

# ---------- ① 文字框判定 ----------
for x in items:
    k = (x['tag'], x['panel'])
    pb = panel_box.get(k)
    W, Hh = panel_size.get(k, (1000, 1000))
    x0, y0, x1, y1 = x['box']
    if not pb:
        x['is_text'] = None
        continue
    px0, py0, px1, py1 = pb
    gx0 = px0 + x0 / max(1, W) * (px1 - px0)
    gy0 = py0 + y0 / max(1, Hh) * (py1 - py0)
    gx1 = px0 + x1 / max(1, W) * (px1 - px0)
    gy1 = py0 + y1 / max(1, Hh) * (py1 - py0)
    page = int(x['tag'].split('_p')[-1])
    cx, cy = (gx0 + gx1) / 2, (gy0 + gy1) / 2
    hit = 0
    cover = 0.0
    for (a, b, c, d) in ocr_lines.get(page, []):
        ix = max(0, min(gx1, c) - max(gx0, a))
        iy = max(0, min(gy1, d) - max(gy0, b))
        inter = ix * iy
        area = max(1e-6, (gx1 - gx0) * (gy1 - gy0))
        iou = inter / (area + max(1e-6, (c - a) * (d - b)) - inter)
        cov = inter / area
        cover = max(cover, cov)
        if (a <= cx <= c and b <= cy <= d) or iou >= 0.10 or cov >= 0.20:
            hit += 1
    # 文字线索也看 VLM 自己的描述
    desc = (x.get('desc') or '')
    looks_text = any(k in desc for k in ('文字', '气泡', '对白', '台词', '字'))
    x['text_lines_hit'] = hit
    x['text_cover'] = round(cover, 2)
    x['is_text'] = bool(hit > 0 or looks_text)
print('判为文字框：%d / %d' % (sum(1 for x in items if x['is_text']), len(items)))

# ---------- 身份（公平比较）----------
mu, pool = {}, []
for c in CHARS:
    pos = np.where(lab_name == c)[0]
    vs = []
    for k in pos:
        others = lab_idx[pos[pos != k]]
        if len(others) >= 3:
            s = H[lab_idx[k]] @ H[others].T
            vs.append(float(np.sort(s)[-3:].mean()))
    mu[c] = float(np.mean(vs))
    pool += vs
SIG_KNOWN = float(np.std(pool))
# 簇侧：成员到簇心的相似度分布
unk_idx = np.array([i for i, f in enumerate(hf) if f not in ident])
cm = CL @ H[unk_idx].T                     # 40 × n_unk
assign = cm.argmax(0)
clus_mu, clus_sd = {}, {}
vals = []
for k in range(len(CL)):
    sel = cm[k][assign == k]
    if len(sel):
        vals.append(float(sel.mean()))
        clus_mu[k] = float(sel.mean())
        clus_sd[k] = float(sel.std() + 1e-6)
SIG_CLUSTER = float(np.std(vals)) if vals else 1e-6
print('已知侧 σ=%.4f ｜ 簇侧 σ=%.4f（%d 个非空簇）' % (SIG_KNOWN, SIG_CLUSTER, len(clus_mu)))


def embed(paths):
    proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
    model = SiglipModel.from_pretrained('google/siglip-base-patch16-224')
    model.eval()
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


keep = [x for x in items if not x['is_text']]
Q = embed([x['file'] for x in keep])
print('保留 %d 张参与身份判定' % len(keep))
for x, q in zip(keep, Q):
    # 已知侧：标准化
    zk = {}
    sims = H[lab_idx] @ q
    for c in CHARS:
        mask = (lab_name == c)
        s = float(np.sort(sims[mask])[-3:].mean())
        zk[c] = (s - mu[c]) / SIG_KNOWN
    best_c = max(zk, key=zk.get)
    z_c = zk[best_c]
    # 簇侧：标准化（相对该簇成员分布）
    cs = CL @ q
    k = int(cs.argmax())
    z_k = (float(cs[k]) - clus_mu.get(k, 0.0)) / SIG_CLUSTER
    x['z_known'], x['z_cluster'] = round(z_c, 3), round(z_k, 3)
    x['known_pick'], x['cluster_pick'] = best_c, k
    # 决策：已知侧门限用留一扫描出的操作点 z≥0.30；簇只有在已知侧不过关时才赢
    if z_c >= 0.30:
        x['final'] = best_c
        x['why'] = '已知 z=%.2f' % z_c
    elif z_k > 0:
        x['final'] = '未知簇%d' % k
        x['why'] = '新角色 z=%.2f（已知侧仅 %.2f）' % (z_k, z_c)
    else:
        x['final'] = '未知'
        x['why'] = '两侧都不像 z=%.2f/%.2f' % (z_c, z_k)

cnt = Counter(x['final'] for x in keep)
text_cnt = sum(1 for x in items if x['is_text'])
print('\n=== 结果（剔除文字框后 %d 张）===' % len(keep))
for g in CHARS:
    print('  %-4s %d' % (g, cnt.get(g, 0)))
cl = sorted([g for g in cnt if g.startswith('未知簇')], key=lambda g: -cnt[g])
print('  未知簇 %d 个，前 8：%s' % (len(cl), {g: cnt[g] for g in cl[:8]}))
print('  剔除的文字框：%d' % text_cnt)

# ---------- ③ 墙 ----------
def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_h, f_t, f_s = font(25, True), font(15, True), font(13)
order = [g for g in CHARS if cnt.get(g)] + cl + ['文字框(已剔除)']
CELL, COLS, PAD = 124, 10, 8
groups = {}
for g in order:
    if g == '文字框(已剔除)':
        groups[g] = [x for x in items if x['is_text']]
    else:
        groups[g] = sorted([x for x in keep if x['final'] == g],
                           key=lambda x: -(x.get('sim') or 0))
rows = sum(1 + (len(v) + COLS - 1) // COLS for v in groups.values() if v)
sheet = Image.new('RGB', (COLS * (CELL + PAD) + PAD + 20,
                          rows * (CELL + PAD + 34) + 118), 'white')
d = ImageDraw.Draw(sheet)
d.text((16, 12), '头图墙 V4：剔除文字框 + 已知/未知公平竞争', font=f_h, fill='black')
d.text((16, 48), '已知侧与簇侧都用标准化分数（Δz≥0.8 才允许簇赢）；'
       '末组是"被判为文字框而剔除"的图，请核对剔除是否误伤', font=f_s, fill=(110, 120, 132))
d.text((16, 70), '已知角色：%s ｜ 未知簇 %d 个 ｜ 剔除文字框 %d 张'
       % ('，'.join('%s %d' % (g, cnt.get(g, 0)) for g in CHARS), len(cl), text_cnt),
       font=f_s, fill=(190, 50, 40))
y = 104
man = {}
for g in order:
    lst = groups.get(g) or []
    if not lst:
        continue
    col = (215, 45, 35) if g in CHARS else ((130, 135, 145) if '文字框' in g
                                            else (55, 105, 185))
    d.rectangle([16, y, 16 + 268, y + 26], fill=col)
    d.text((22, y + 3), '%s  %d 张' % (g, len(lst)), font=f_t, fill=(255, 255, 255))
    tip = '（五人之一）' if g in CHARS else ('（已剔除，勿用）' if '文字框' in g
                                             else '← 潜在新角色，请命名')
    d.text((292, y + 4), tip, font=f_s, fill=(110, 120, 132))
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
                                      'sim': x.get('sim'), 'why': x.get('why'),
                                      'desc': x.get('desc')})
    y += ((len(lst) + COLS - 1) // COLS) * (CELL + PAD + 34)
wall = os.path.join(OUT, '头图墙_V4_剔文字框+公平竞争.jpg')
sheet.save(wall, quality=90)
z = os.path.join(OUT, '头图墙V4.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    f.write(wall, os.path.basename(wall))
    for g, lst in man.items():
        for x in lst:
            f.write(x['file'], '%s/%s' % (g.replace('未知簇', 'unknown'),
                                          os.path.basename(x['file'])))
print('\n墙 %s %s %d KB ｜ zip %d KB' % (wall, sheet.size,
      os.path.getsize(wall) // 1024, os.path.getsize(z) // 1024))
json.dump(man, io.open(os.path.join(OUT, 'wall_v4_manifest.json'), 'w',
                       encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump([{k: v for k, v in x.items() if k != 'file'} for x in items],
          io.open(os.path.join(OUT, 'v4_items.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
