# -*- coding: utf-8 -*-
"""P0-5 重跑（v9）：在每个格图上用 step06 的「只框头」prompt 直接检测头框 → 框位必对。
  身份：裁出的头图（×3 放大，与 heads_v4 同口径）→ SigLIP 全库检索 + 标签传播。
"""
import concurrent.futures as cf
import io
import json
import inspect
import os
import sys
import types
import importlib.machinery
import zipfile
from collections import Counter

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
from PIL import Image, ImageDraw, ImageFont
import vlm
from transformers import AutoProcessor, SiglipModel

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

# step06 原样的"只框头"prompt
PROMPT = '''这是一格漫画。请给出画面中**每个可见人物的头部**外接框（含头发，**不含肩膀和身体**）。

坐标用 0-1000 归一化，相对这张图：[左, 上, 宽, 高]。

输出 JSON：
{"heads":[{"bbox":[x,y,w,h],"desc":"发型+发色+瞳色+显著配饰，用于辨认","conf":0.0}]}

规则：
1. 只框头部：下边界到下巴/颈部为止，**不要包含肩膀、胸部和手臂**。
2. 头部是竖长的：**宽应小于高**（宽 ≤ 高度的 1.2 倍）。框得太宽说明框进了身体。
3. 远景里的小人物、群像里的每个头都要框，不要因为小就跳过。
4. 不要框台词气泡、不要框整格。
5. 侧脸、背影也照框。
6. 只输出 JSON。'''


def ask(path):
    sig = inspect.signature(vlm.ask_img)
    kw = {}
    for k in ['max_tokens', 'temperature', 'json_only']:
        if k in sig.parameters:
            kw[k] = {'max_tokens': 900, 'temperature': 0.02, 'json_only': True}[k]
    for attempt in range(2):
        try:
            txt, u = vlm.ask_img(path, PROMPT, **kw)
            d = json.loads(txt)
            return path, (d.get('heads') or []), u
        except Exception as e:
            if attempt:
                return path, [], {'err': str(e)[:80]}
    return path, [], {}


jobs = [(r['tag'], i, p) for r in FIN for i, p in enumerate(r['crops'], 1)]
print('待检测格图 %d 张，并发 4' % len(jobs))
res = {}
with cf.ThreadPoolExecutor(4) as ex:
    futs = {ex.submit(ask, p): (tag, i, p) for tag, i, p in jobs}
    for k, f in enumerate(cf.as_completed(futs), 1):
        tag, i, p = futs[f]
        path, heads, u = f.result()
        res[(tag, i)] = heads
        print('  [%d/%d] %s 格%d → %d 个头  %s'
              % (k, len(jobs), tag, i, len(heads), str(u)[:60]), flush=True)
json.dump({('%s|%d' % k): v for k, v in res.items()},
          io.open(os.path.join(OUT, 'heads_rerun.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# 身份
proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
model = SiglipModel.from_pretrained('google/siglip-base-patch16-224')
model.eval()


def embed(paths):
    out = []
    for i in range(0, len(paths), 16):
        ims = [Image.open(p).convert('RGB') for p in paths[i:i + 16]]
        inp = proc(images=ims, return_tensors='pt')
        import torch
        with torch.no_grad():
            v = model.get_image_features(**inp)
            if not torch.is_tensor(v):
                v = v.pooler_output
        v = v / v.norm(dim=-1, keepdim=True)
        out.append(v.numpy().astype('float32'))
    return np.vstack(out) if out else np.zeros((0, 768), 'float32')


crop_paths, crop_meta = [], []
for (tag, i), heads in res.items():
    src = next(r for r in FIN if r['tag'] == tag)['crops'][i - 1]
    im = Image.open(src).convert('RGB')
    W, H0 = im.size
    for hi, hd in enumerate(heads, 1):
        b = hd.get('bbox')
        if not b or len(b) != 4:
            continue
        x, y, w, hh = [float(v) for v in b]
        if w > 0 and hh > 0 and w < 60 and hh < 60:      # 0-1 归一化兜底
            x, y, w, hh = x * 1000, y * 1000, w * 1000, hh * 1000
        x0, y0 = max(0, x / 1000 * W), max(0, y / 1000 * H0)
        x1, y1 = min(W, (x + w) / 1000 * W), min(H0, (y + hh) / 1000 * H0)
        if x1 - x0 < 8 or y1 - y0 < 8:
            continue
        big = im.resize((W * 3, H0 * 3), Image.LANCZOS)   # 与 step06 同口径
        hc = big.crop((int(x0 * 3), int(y0 * 3), int(x1 * 3), int(y1 * 3)))
        p = os.path.join(OUT, 'rerun_%s_g%d_h%d.jpg' % (tag, i, hi))
        hc.save(p, quality=92)
        crop_paths.append(p)
        crop_meta.append({'tag': tag, 'panel': i, 'box': [x0, y0, x1, y1],
                          'desc': hd.get('desc', ''), 'conf': hd.get('conf')})
emb = embed(crop_paths)
stats = Counter()
for m, v in zip(crop_meta, emb):
    s = v @ H.T
    nm, sim, why = None, 0.0, '无'
    for j in np.argsort(-s)[:5]:
        if hf[j] in ident:
            nm, sim, why = ident[hf[j]], float(s[j]), '直连'
            break
        s2 = H[j] @ H[pool_idx].T
        k = int(np.argmax(s2))
        if float(s2[k]) >= 0.70:
            nm, sim, why = pool_name[k], float(s2[k]), '传播'
            break
        sim, why = float(s2[k]), '弱'
        break
    m['name'], m['sim'], m['why'] = nm, round(sim, 3), why
    stats['已命名' if nm else '未定'] += 1


def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_lab, f_s, f_t = font(20, True), font(14), font(16, True)
sheets = []
for r in FIN:
    tag = r['tag']
    crops = r['crops']
    nrow = (len(crops) + 1) // 2
    sheet = Image.new('RGB', (2 * 720, nrow * 640 + 100), 'white')
    d = ImageDraw.Draw(sheet)
    d.text((10, 10), '%s  p%04d  焦点=%s   ｜ 重跑：在格图上直接检测头框（step06 同 prompt）'
           % (tag, r['page'], r['focus']), font=f_lab, fill='black')
    d.text((10, 42), '红框=判为这五人之一；灰框=未定；标签=名字+相似度；框内为该头图的裁切范围',
           font=f_s, fill=(110, 120, 132))
    for pi, crop in enumerate(crops, 1):
        rr, cc = (pi - 1) // 2, (pi - 1) % 2
        ox, oy = cc * 720, 100 + rr * 640
        im = Image.open(crop).convert('RGB')
        W0, H0 = im.size
        sc = min(690 / W0, 400 / H0, 1.0)
        im2 = im.resize((max(1, int(W0 * sc)), max(1, int(H0 * sc))))
        W1, H1 = im2.size
        sheet.paste(im2, (ox + 12, oy + 8))
        mine = [m for m in crop_meta if m['tag'] == tag and m['panel'] == pi]
        for m in mine:
            x0, y0, x1, y1 = m['box']
            gx0, gy0, gx1, gy1 = x0 * sc, y0 * sc, x1 * sc, y1 * sc
            col = (215, 45, 35) if m['name'] else (150, 155, 165)
            d.rectangle([ox + 12 + gx0, oy + 8 + gy0, ox + 12 + gx1, oy + 8 + gy1],
                        outline=col, width=3)
            lbl = '%s %.2f' % (m['name'] or '未定', m['sim'])
            ly = max(oy + 8, oy + 8 + gy0 - 23)
            d.rectangle([ox + 12 + gx0, ly, ox + 12 + gx0 + 10 * len(lbl) + 6, ly + 22],
                        fill=col)
            d.text((ox + 15 + gx0, ly + 1), lbl, font=f_t, fill=(255, 255, 255))
        y = oy + 14 + H1
        d.text((ox + 14, y), '格%d  检测到 %d 个头' % (pi, len(mine)), font=f_s,
               fill=(30, 50, 90))
        y += 20
        for m in mine[:4]:
            d.text((ox + 14, y), '%s %.2f（%s） %s' % (m['name'] or '未定', m['sim'],
                   m['why'], (m['desc'] or '')[:22]), font=f_s, fill=(110, 120, 132))
            y += 18
        for ln in [x for x in r['lines'] if x['panel'] == pi][:2]:
            d.text((ox + 14, y), '▸ %s：「%s」' % (ln.get('speaker_final') or
                   ln.get('speaker_ref') or '?', (ln['text'] or '')[:24]), font=f_s,
                   fill='black')
            y += 18
    sp = os.path.join(OUT, '%s_v9.jpg' % tag)
    sheet.save(sp, quality=90)
    sheets.append(sp)
    print('%s  %d KB' % (os.path.basename(sp), os.path.getsize(sp) // 1024))

print('\n统计：%s ｜ 头框总数 %d' % (dict(stats), len(crop_meta)))
z = os.path.join(OUT, 'P0五页_重跑线框_v9.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for p in sheets:
        f.write(p, os.path.basename(p))
print('zip %s %d KB' % (z, os.path.getsize(z) // 1024))
json.dump(crop_meta, io.open(os.path.join(OUT, 'rerun_heads_meta.json'), 'w',
                             encoding='utf-8'), ensure_ascii=False, indent=1)
