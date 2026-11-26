# -*- coding: utf-8 -*-
"""V5：在 5 页【整页图】上用 step06 原 prompt 检测头（与 heads_v4 完全同一管线）
   → 查询图与锚点同域；身份 = 全库最近邻(直连) / 未知簇(质心)；文字框用 OCR 重叠剔除。
"""
import concurrent.futures as cf
import inspect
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
sys.path.insert(0, os.path.join(os.getcwd(), 'tools', 'pipeline'))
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
import vlm
from PIL import Image, ImageDraw, ImageFont
from transformers import AutoProcessor, SiglipModel

OUT = 'data/tmp/pilot5'
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: p for p, v in T['person'].items() for e in v['entries']}
CL = np.load(os.path.join(OUT, 'unk_clusters.npy'))
FIN = json.load(io.open(os.path.join(OUT, 'final.json'), encoding='utf-8'))

PROMPT = '''这是一页漫画。请给出画面中**每个可见人物的头部**外接框（含头发，**不含肩膀和身体**）。

坐标用 0-1000 归一化，相对这张图：[左, 上, 宽, 高]。

输出 JSON：
{"heads":[{"bbox":[x,y,w,h],"desc":"发型+发色+瞳色+显著配饰，用于辨认","conf":0.0}]}

规则：
1. 只框头部：下边界到下巴/颈部为止，**不要包含肩膀、胸部和手臂**。
2. 头部是竖长的：**宽应小于高**（宽 ≤ 高度的 1.2 倍）。
3. 远景里的小人物、群像里的每个头都要框。
4. **不要框台词气泡、旁白框、拟声字等纯文字区域**。
5. 侧脸、背影也照框。 6. 只输出 JSON。'''

pages = {}
for r in FIN:
    f = r['file']
    pages[r['page']] = {'file': f, 'tag': r['tag']}


def ask(item):
    pg, info = item
    sig = inspect.signature(vlm.ask_img)
    kw = {}
    for k in ['max_tokens', 'temperature', 'json_only']:
        if k in sig.parameters:
            kw[k] = {'max_tokens': 3000, 'temperature': 0.02, 'json_only': False}[k]
    try:
        txt, u = vlm.ask_img(info['file'], PROMPT, **kw)
        try:
            d = json.loads(txt[txt.index('{'):txt.rindex('}') + 1])
        except Exception:
            d = {'heads': []}
            for m in re.finditer(r'\{[^{}]*"bbox"\s*:\s*\[([^\]]+)\]', txt):
                nums = [float(x) for x in m.group(1).split(',')]
                if len(nums) == 4:
                    d['heads'].append({'bbox': nums, 'desc': '', 'conf': 0.6})
        return pg, d.get('heads') or [], u
    except Exception as e:
        return pg, [], {'err': str(e)[:70]}


print('整页检测：%d 页（并发 3）' % len(pages))
res = {}
with cf.ThreadPoolExecutor(3) as ex:
    for pg, heads, u in ex.map(ask, list(pages.items())):
        res[pg] = heads
        print('  p%04d → %d 个头  %s' % (pg, len(heads), str(u)[:60]), flush=True)
json.dump({str(k): v for k, v in res.items()},
          io.open(os.path.join(OUT, 'page_heads_v5.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# OCR 行（页归一化）
def xyxy(b):
    x, y, w, h = [float(v) for v in b]
    if w > x and h > y and x < 500:
        return x, y, w, h
    return x, y, x + w, y + h


ocr = defaultdict(list)
for line in io.open('data/ocr.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for ln in r.get('lines', []):
        nb = ln.get('norm') or ln.get('box')
        if nb:
            ocr[r.get('page')].append(xyxy(nb))

# 裁图 + 文字判定
proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
model = SiglipModel.from_pretrained('google/siglip-base-patch16-224')
model.eval()
REC = []
for pg, heads in res.items():
    info = pages[pg]
    im = Image.open(info['file']).convert('RGB')
    W, Hh = im.size
    big = im.resize((W * 3, Hh * 3), Image.LANCZOS)
    for i, hd in enumerate(heads, 1):
        b = hd.get('bbox')
        if not b or len(b) != 4:
            continue
        x, y, w, h = [float(v) for v in b]
        if w < 60 and h < 60 and x < 60:
            x, y, w, h = x * 1000, y * 1000, w * 1000, h * 1000
        if w > 0 and h > 0 and w > h * 2.2:          # 太扁 → 多半是文字条
            pass
        x0, y0 = max(0, x / 1000 * W), max(0, y / 1000 * Hh)
        x1, y1 = min(W, (x + w) / 1000 * W), min(Hh, (y + h) / 1000 * Hh)
        if x1 - x0 < 8 or y1 - y0 < 8:
            continue
        p = os.path.join(OUT, 'v5_p%04d_h%d.jpg' % (pg, i))
        big.crop((int(x0 * 3), int(y0 * 3), int(x1 * 3), int(y1 * 3))).save(p, quality=92)
        cx, cy = (x0 + x1) / 2 / W * 1000, (y0 + y1) / 2 / Hh * 1000
        area = max(1e-6, (x1 - x0) * (y1 - y0))
        cover = 0.0
        for (a, b2, c, d) in ocr.get(pg, []):
            ix = max(0, min(x / 1000 * W, c) - max(x0 / W * 1000, a))
            ix = max(0, min((x0 + x1) / 2 / W * 1000, c) - max(x0 / W * 1000, a))
            iy = max(0, min((y0 + y1) / 2 / Hh * 1000, d) - max(y0 / Hh * 1000, b2))
            inside = (a <= (x0 + x1) / 2 / W * 1000 <= c and
                      b2 <= (y0 + y1) / 2 / Hh * 1000 <= d)
            if inside:
                cover = max(cover, 1.0)
        desc = hd.get('desc') or ''
        looks_text = any(k in desc for k in ('文字', '气泡', '对白', '台词'))
        REC.append({'page': pg, 'tag': info['tag'], 'h': i, 'file': p,
                    'box': [x0, y0, x1, y1], 'size': (W, Hh),
                    'desc': desc, 'is_text': bool(cover >= 1.0 or looks_text)})
print('\n检出 %d 个框，判为文字 %d 个' % (len(REC), sum(1 for x in REC if x['is_text'])))

keep = [x for x in REC if not x['is_text']]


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


Q = embed([x['file'] for x in keep])
CHARS = sorted(set(str(v) for v in ident.values()))
PROTO = []
for c in CHARS:
    v = H[[hidx[e['file']] for p2, v2 in T['person'].items() if p2 == c
           for e in v2['entries'] if e['file'] in hidx]].mean(0)
    PROTO.append(v / (np.linalg.norm(v) + 1e-9))
PROTO = np.vstack(PROTO)

for x, q in zip(keep, Q):
    # 直连：全库最近邻若已命名
    s = H @ q
    order = np.argsort(-s)
    direct = None
    for j in order[:3]:
        if hf[j] in ident:
            direct = (ident[hf[j]], float(s[j]))
            break
    sk = PROTO @ q
    sc = CL @ q
    vals = np.concatenate([sk, sc])
    z = (vals - vals.mean()) / (vals.std() + 1e-6)
    o = np.argsort(-z)
    b, sec = int(o[0]), int(o[1])
    x['z'], x['margin'] = round(float(z[b]), 2), round(float(z[b] - z[sec]), 2)
    x['direct'] = direct
    if direct and direct[1] >= 0.93:              # 直连且很像 → 采信
        x['final'] = direct[0]
        x['why'] = '直连 %.3f' % direct[1]
    elif b < len(CHARS):
        x['final'] = CHARS[b]
        x['why'] = '质心 z=%.2f' % z[b]
    elif x['margin'] >= 0.35:
        x['final'] = '未知簇%d' % (b - len(CHARS))
        x['why'] = '新角色 z=%.2f' % z[b]
    else:
        x['final'] = '未知'
        x['why'] = '分不开'

cnt = Counter(x['final'] for x in keep)
print('\n=== V5 结果（整页检测，%d 个框，剔文字 %d）===' % (len(keep), len(REC) - len(keep)))
print('  已知：%s' % {c: cnt.get(c, 0) for c in CHARS})
cl = sorted([g for g in cnt if g.startswith('未知簇')], key=lambda g: -cnt[g])
print('  未知簇 %d 个（前6：%s）｜ 未知(分不开) %d'
      % (len(cl), {g: cnt[g] for g in cl[:6]}, cnt.get('未知', 0)))

# 墙
def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_h, f_t, f_s = font(25, True), font(15, True), font(13)
order = [c for c in CHARS if cnt.get(c)] + cl + (['未知'] if cnt.get('未知') else []) \
    + ['文字框(已剔除)']
grp = {}
for g in order:
    grp[g] = ([x for x in REC if x['is_text']] if '文字框' in g
              else sorted([x for x in keep if x['final'] == g],
                          key=lambda x: -(x.get('z') or 0)))
CELL, COLS, PAD = 124, 10, 8
rows = sum(1 + (len(v) + COLS - 1) // COLS for v in grp.values() if v)
sheet = Image.new('RGB', (COLS * (CELL + PAD) + PAD + 20,
                          rows * (CELL + PAD + 34) + 120), 'white')
d = ImageDraw.Draw(sheet)
d.text((16, 12), '头图墙 V5：整页检测（与 heads_v4 同管线）→ 查询与锚点同域', font=f_h,
       fill='black')
d.text((16, 48), '已知：%s ｜ 未知簇 %d 个 ｜ 文字框剔除 %d 个'
       % ('，'.join('%s %d' % (c, cnt.get(c, 0)) for c in CHARS), len(cl),
          len(REC) - len(keep)), font=f_s, fill=(190, 50, 40))
y = 100
man = {}
for g in order:
    lst = grp.get(g) or []
    if not lst:
        continue
    col = (215, 45, 35) if g in CHARS else ((130, 135, 145) if '文字框' in g
                                            else (55, 105, 185))
    d.rectangle([16, y, 16 + 268, y + 26], fill=col)
    d.text((22, y + 3), '%s  %d 张' % (g, len(lst)), font=f_t, fill=(255, 255, 255))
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
        d.text((ox, oy + CELL + 2), 'z%.2f p%d-%d' % (x.get('z') or 0, x['page'], x['h']),
               font=f_t, fill=col)
        d.text((ox, oy + CELL + 19), (x.get('why') or '')[:22], font=f_s,
               fill=(120, 130, 145))
        man.setdefault(g, []).append({'file': x['file'], 'page': x['page'],
                                      'h': x['h'], 'z': x.get('z'),
                                      'why': x.get('why'), 'desc': x.get('desc')})
    y += ((len(lst) + COLS - 1) // COLS) * (CELL + PAD + 34)
wall = os.path.join(OUT, '头图墙_V5_整页同管线.jpg')
sheet.save(wall, quality=90)
z = os.path.join(OUT, '头图墙V5.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    f.write(wall, os.path.basename(wall))
    for g, lst in man.items():
        for x in lst:
            f.write(x['file'], '%s/%s' % (g.replace('未知簇', 'unknown'),
                                          os.path.basename(x['file'])))
print('\n墙 %s %s %d KB ｜ zip %d KB' % (wall, sheet.size,
      os.path.getsize(wall) // 1024, os.path.getsize(z) // 1024))
json.dump(man, io.open(os.path.join(OUT, 'wall_v5_manifest.json'), 'w',
                       encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump([{k: v for k, v in x.items() if k != 'size'} for x in REC],
          io.open(os.path.join(OUT, 'v5_items.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
