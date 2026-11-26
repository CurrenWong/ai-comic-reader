# -*- coding: utf-8 -*-
"""补齐 v9 失败的 2 个格（p236 格7、p48 格1）：加大 max_tokens + 截断 JSON 打捞，合并后重出印像。
"""
import io
import inspect
import json
import os
import re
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
import torch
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
RES = json.load(io.open(os.path.join(OUT, 'heads_rerun.json'), encoding='utf-8'))
META = json.load(io.open(os.path.join(OUT, 'rerun_heads_meta.json'), encoding='utf-8'))

PROMPT = '''这是一格漫画。请给出画面中**每个可见人物的头部**外接框（含头发，**不含肩膀和身体**）。
坐标用 0-1000 归一化，相对这张图：[左, 上, 宽, 高]。
输出 JSON：{"heads":[{"bbox":[x,y,w,h],"desc":"发型+发色+瞳色+显著配饰","conf":0.0}]}
规则：1. 只框头部（到下巴为止，不含肩）2. 宽应小于高 3. 远景小人物、群像每个头都要框
4. 不框气泡、不框整格 5. 侧脸背影也框 6. 只输出 JSON，保持简短。'''


def salvage(txt):
    """截断 JSON 打捞：逐个 {} 配对，能收多少收多少"""
    heads = []
    for m in re.finditer(r'\{[^{}]*"bbox"\s*:\s*\[([^\]]+)\]', txt):
        try:
            nums = [float(x) for x in m.group(1).split(',')]
        except Exception:
            continue
        if len(nums) == 4:
            seg = txt[m.start():m.start() + 220]
            dm = re.search(r'"desc"\s*:\s*"([^"]{0,60})', seg)
            heads.append({'bbox': nums, 'desc': dm.group(1) if dm else '',
                          'conf': 0.7, 'salvaged': True})
    return heads


todo = []
for tag, i in [('老君_p0236', 7), ('清凝_p0048', 1)]:
    k = '%s|%d' % (tag, i)
    if not RES.get(k):
        todo.append((tag, i))
print('待补跑：%s' % todo)

for tag, i in todo:
    src = next(r for r in FIN if r['tag'] == tag)['crops'][i - 1]
    sig = inspect.signature(vlm.ask_img)
    kw = {}
    for kk in ['max_tokens', 'temperature', 'json_only']:
        if kk in sig.parameters:
            kw[kk] = {'max_tokens': 2500, 'temperature': 0.02, 'json_only': False}[kk]
    try:
        txt, u = vlm.ask_img(src, PROMPT, **kw)
        heads = []
        try:
            heads = json.loads(txt[txt.index('{'):txt.rindex('}') + 1]).get('heads') or []
        except Exception:
            heads = salvage(txt)
        RES['%s|%d' % (tag, i)] = heads
        print('  %s 格%d → %d 个头（%s）%s' % (tag, i, len(heads),
              '打捞' if heads and heads[0].get('salvaged') else '正常',
              str(u)[:60]))
    except Exception as e:
        print('  %s 格%d 仍失败：%s' % (tag, i, str(e)[:80]))
json.dump(RES, io.open(os.path.join(OUT, 'heads_rerun.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# 新头的身份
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


have = {(m['tag'], m['panel'], tuple(round(x / 3) for x in m['box']))
        for m in META}
new_paths, new_meta = [], []
for tag, i in todo:
    src = next(r for r in FIN if r['tag'] == tag)['crops'][i - 1]
    im = Image.open(src).convert('RGB')
    W, H0 = im.size
    big = im.resize((W * 3, H0 * 3), Image.LANCZOS)
    for hi, hd in enumerate(RES.get('%s|%d' % (tag, i), []), 1):
        b = hd.get('bbox')
        if not b or len(b) != 4:
            continue
        x, y, w, hh = [float(v) for v in b]
        if w < 60 and hh < 60 and x < 60:
            x, y, w, hh = x * 1000, y * 1000, w * 1000, hh * 1000
        x0, y0 = max(0, x / 1000 * W), max(0, y / 1000 * H0)
        x1, y1 = min(W, (x + w) / 1000 * W), min(H0, (y + hh) / 1000 * H0)
        if x1 - x0 < 8 or y1 - y0 < 8:
            continue
        p = os.path.join(OUT, 'rerun_%s_g%d_h%d.jpg' % (tag, i, hi))
        big.crop((int(x0 * 3), int(y0 * 3), int(x1 * 3), int(y1 * 3))).save(p, quality=92)
        new_paths.append(p)
        new_meta.append({'tag': tag, 'panel': i, 'box': [x0, y0, x1, y1],
                         'desc': hd.get('desc', ''), 'conf': hd.get('conf')})
if new_paths:
    emb = embed(new_paths)
    for m, v in zip(new_meta, emb):
        s = v @ H.T
        nm, sim, why = None, 0.0, '无'
        for j in np.argsort(-s)[:5]:
            if hf[j] in ident:
                nm, sim, why = ident[hf[j]], float(s[j]), '直连'
                break
            s2 = H[j] @ H[pool_idx].T
            k = int(np.argmax(s2))
            nm, sim, why = (pool_name[k] if float(s2[k]) >= 0.70 else None), \
                float(s2[k]), '传播'
            break
        m['name'], m['sim'], m['why'] = nm, round(sim, 3), why
    META += new_meta
    json.dump(META, io.open(os.path.join(OUT, 'rerun_heads_meta.json'), 'w',
                            encoding='utf-8'), ensure_ascii=False, indent=1)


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
    d.putalpha if False else None
    d.text((10, 10), '%s  p%04d  焦点=%s   ｜ 格图内直接检测头框 + 域一致身份（v9 补齐版）'
           % (tag, r['page'], r['focus']), font=f_lab, fill='black')
    d.text((10, 42), '红框=判为这五人之一；灰框=未定；标签=名字+相似度。格下：检测数/证据/（VLM 台词，仅供参考）',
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
        mine = [m for m in META if m['tag'] == tag and m['panel'] == pi]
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
        d.text((ox + 14, y), '格%d  检测 %d 个头' % (pi, len(mine)), font=f_s,
               fill=(30, 50, 90))
        y += 20
        for m in mine[:4]:
            d.text((ox + 14, y), '%s %.2f（%s）%s' % (m['name'] or '未定', m['sim'],
                   m['why'], (m['desc'] or '')[:20]), font=f_s, fill=(110, 120, 132))
            y += 18
        for ln in [x for x in r['lines'] if x['panel'] == pi][:2]:
            d.text((ox + 14, y), '▸ %s：「%s」' % (ln.get('speaker_final') or
                   ln.get('speaker_ref') or '?', (ln['text'] or '')[:24]), font=f_s,
                   fill='black')
            y += 18
    sp = os.path.join(OUT, '%s_v9b.jpg' % tag)
    sheet.save(sp, quality=90)
    sheets.append(sp)
    print('%s  %d KB' % (os.path.basename(sp), os.path.getsize(sp) // 1024))

cnt = Counter(m['name'] or '未定' for m in META)
print('\n头框总数 %d ｜ 身份分布 %s' % (len(META), dict(cnt)))
z = os.path.join(OUT, 'P0五页_重跑线框_v9b_补齐.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for p in sheets:
        f.write(p, os.path.basename(p))
print('zip %s %d KB' % (z, os.path.getsize(z) // 1024))
