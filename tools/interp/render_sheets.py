# -*- coding: utf-8 -*-
"""解读框版 v2：同时画 ①小头框（每个头带判定）②人物框（带身份+来源）③两者连线 ④底部台词/身份清单
   目的：让"有没有认出来、认成谁、依据哪条路径"在图上可追溯。
"""
import io
import json
import os
import sys
import types
import importlib.machinery
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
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


import argparse
_ap = argparse.ArgumentParser(description='渲染双图层框版')
_ap.add_argument('--outdir', default='data/tmp/interp5c')
_ap.add_argument('--pages', default='48,236,718,875,957')
_A = _ap.parse_args()
OUT = _A.outdir
PAGES = [int(x) for x in _A.pages.split(',') if x.strip()]

MODELS = [('siglip', 'google/siglip-base-patch16-224', 'data/tmp/emb_siglipbasepatch16224',
           'siglip'),
          ('clip', 'openai/clip-vit-base-patch32', 'data/tmp/emb_clipvitbasepatch32', 'clip'),
          ('dino', 'facebook/dinov2-small', 'data/tmp/emb_dinov2small', 'dino')]
D = json.load(io.open(os.path.join(OUT, 'd_layer.json'), encoding='utf-8'))
C = {int(k): v for k, v in json.load(io.open(os.path.join(OUT, 'c_layer.json'),
                                            encoding='utf-8')).items()}
E = json.load(io.open(os.path.join(OUT, 'e_layer.json'), encoding='utf-8'))
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
CHARS = sorted({str(p) for p in T['person']})
GATE = json.load(io.open('data/tmp/id_ens.jsonl.summary.json', encoding='utf-8'))['gate']
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
ocr = {json.loads(l)['page']: json.loads(l) for l in
       io.open('data/ocr.jsonl', encoding='utf-8') if l.strip()}
vlm_pages = {}
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    vlm_pages[r['file']] = r.get('vlm') or {}
rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]
pan_rows = {r['page']: r for r in (json.loads(l) for l in
                                   io.open('data/panels.jsonl', encoding='utf-8') if l.strip())}
cards = {c.get('page'): c for c in (E.get('cards') or [])}


def font(sz, bold=False):
    for p in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


# ---------- 头：页面坐标 ----------
def head_page_boxes(pg):
    out = []
    for r in rows:
        if r['page'] != pg:
            continue
        pbox = None
        for p in (pan_rows.get(pg, {}).get('panels') or []):
            if str(p.get('id')) == str(r['panel']) and p.get('bbox'):
                pbox = [float(v) for v in p['bbox']]
        im0 = None
        for h in r.get('heads') or []:
            if h.get('dup_of'):
                continue
            bp = h.get('bbox_page')
            if bp:
                gx0, gy0 = bp[0], bp[1]
                gw, gh = bp[2], bp[3]
            else:
                bb = h.get('bbox_in_panel')
                if bb:
                    nx0, ny0, nx1, ny1 = [float(v) for v in bb]
                elif pbox and (h.get('bbox_px') or h.get('bbox')):
                    if im0 is None:
                        im0 = Image.open(idx[pg]['file'])
                    W0, H0 = im0.size
                    pw, ph = pbox[2] / 1000 * W0 * 3, pbox[3] / 1000 * H0 * 3
                    b2 = h.get('bbox_px') or h.get('bbox')
                    nx0, ny0 = b2[0] / pw * 1000, b2[1] / ph * 1000
                    nx1, ny1 = (b2[0] + b2[2]) / pw * 1000, (b2[1] + b2[3]) / ph * 1000
                elif pbox:
                    nx0 = ny0 = 0
                    nx1 = ny1 = 1000
                else:
                    continue
                gx0 = pbox[0] + nx0 / 1000 * pbox[2]
                gy0 = pbox[1] + ny0 / 1000 * pbox[3]
                gw = (nx1 - nx0) / 1000 * pbox[2]
                gh = (ny1 - ny0) / 1000 * pbox[3]
            out.append({'file': h['file'], 'key': r['key'], 'desc': h.get('desc'),
                        'sc': h.get('score'), 'src': h.get('src') or 'step06',
                        'box': [gx0, gy0, gw, gh],
                        'cx': gx0 + gw / 2, 'cy': gy0 + gh / 2, 'truth': ident.get(h['file'])})
    return out


HEADS = {pg: head_page_boxes(pg) for pg in PAGES}

# ---------- 头身份（真值 > 缓存 > 现场算） ----------
CACHE = os.path.join(OUT, 'head_ens_all.json')
HENS = json.load(io.open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
missing = [h['file'] for pg in PAGES for h in HEADS[pg] if h['file'] not in HENS]

if missing:
    def to_vec(v):
        if torch.is_tensor(v):
            return v
        for at in ('pooler_output', 'image_embeds', 'last_hidden_state'):
            t = getattr(v, at, None)
            if torch.is_tensor(t):
                return t[:, 0] if (at == 'last_hidden_state' and t.dim() == 3) else t
        raise RuntimeError('no emb')
    from transformers import AutoProcessor, SiglipModel, CLIPModel, AutoModel
    ENC, ANCH = {}, {}
    for mk, mid, pre, kind in MODELS:
        proc = AutoProcessor.from_pretrained(mid)
        model = CLIPModel.from_pretrained(mid) if kind == 'clip' else (
            AutoModel.from_pretrained(mid) if kind == 'dino'
            else SiglipModel.from_pretrained(mid))
        model.eval()
        ENC[mk] = (proc, model, kind)
        fs = json.load(io.open(pre + '.json', encoding='utf-8'))
        H = np.load(pre + '.npy').astype('float32')
        H = H / (np.linalg.norm(H, axis=1, keepdims=True) + 1e-9)
        mu = H.mean(0, keepdims=True)
        Xc = H - mu
        U, Sg, Vt = np.linalg.svd(Xc, full_matrices=False)
        Wm = (Vt[:256] / (Sg[:256, None] / np.sqrt(len(Xc)) + 1e-9)).T
        A = Xc @ Wm
        A = A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
        fidx = {f: i for i, f in enumerate(fs)}
        cls = {c: np.array([fidx[f] for f in fs if ident.get(f) == c]) for c in CHARS}
        stat = {}
        for c in CHARS:
            if len(cls[c]) == 0:
                stat[c] = (0.0, 1.0)
                continue
            negs = [float(np.sort(A[cls[c]] @ A[fidx[f]])[-3:].mean())
                    for f in fs if ident.get(f) != c]
            stat[c] = (float(np.mean(negs)), float(np.std(negs) + 1e-9))
        ANCH[mk] = {'A': A, 'cls': cls, 'stat': stat, 'mu': mu, 'Wm': Wm}
    print('要把 %d 个头补算三模型 ensemble…' % len(missing))
    for f in missing:
        try:
            im = Image.open(f).convert('RGB')
        except Exception:
            HENS[f] = {'char': None, 'txt': '无图'}
            continue
        zs = []
        for mk, mid, pre, kind in MODELS:
            proc, model, kind2 = ENC[mk]
            inp = proc(images=[im], return_tensors='pt')
            with torch.no_grad():
                v = to_vec(model.get_image_features(**inp)) if kind2 != 'dino' else to_vec(model(**inp))
            v = (v / v.norm(dim=-1, keepdim=True)).numpy().astype('float32')[0]
            d0 = ANCH[mk]
            q = (v.reshape(1, -1) - d0['mu']) @ d0['Wm']
            q = q[0] / (np.linalg.norm(q[0]) + 1e-9)
            zs.append({c: (float(np.sort(d0['A'][d0['cls'][c]] @ q)[-3:].mean()) - d0['stat'][c][0])
                       / d0['stat'][c][1] for c in CHARS if len(d0['cls'][c])})
        z = {c: float(np.mean([zi[c] for zi in zs])) for c in CHARS}
        b = max(z, key=z.get)
        known = z[b] >= GATE[b]
        HENS[f] = {'char': b if known else None, 'best': b, 'z': round(z[b], 2),
                   'txt': '%s%s %.2f' % (b, '' if known else '(未过门限)', z[b])}
        print('   %-40s %s' % (os.path.basename(f), HENS[f]['txt']))
    json.dump(HENS, io.open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def head_verdict(h):
    if h['truth']:
        return h['truth'], '真值表', True
    r0 = HENS.get(h['file']) or {}
    if r0.get('char'):
        return r0['char'], r0.get('txt', ''), True
    return None, r0.get('txt') or '?', False


# ---------- 画 ----------
def norm_box(b):
    a, b2, c, d = [float(v) for v in b]
    return (a, b2, c, d) if (c > a and d > b2 and a < 600) else (a, b2, a + c, b2 + d)


def build_b(pg):
    rec = ocr.get(pg) or {}
    lines = []
    for i, ln in enumerate(rec.get('lines') or []):
        t = (ln.get('text') or '').strip()
        if not t:
            continue
        x0, y0, x1, y1 = norm_box(ln.get('norm') or ln.get('box') or [0, 0, 0, 0])
        lines.append({'no': i, 'text': t, 'cy': (y0 + y1) / 2, 'h': max(1.0, y1 - y0),
                      'cx': (x0 + x1) / 2})
    out = []
    for p in (vlm_pages.get(idx[pg]['file']) or {}).get('panels') or []:
        bb = p.get('bbox')
        if not bb:
            continue
        x, y, w, h = [float(v) for v in bb]
        ins = [l for l in lines if x <= l['cx'] <= x + w and y <= l['cy'] <= y + h]
        ins.sort(key=lambda l: l['cy'])
        out.append({'id': str(p.get('id')), 'bbox': [x, y, w, h], 'lines': ins})
    return {'file': idx[pg]['file'], 'chapter': idx[pg]['chapter'], 'panels': out}


_COLMAP = {'red': (210, 40, 30), 'orange': (220, 140, 20), 'gray': (140, 145, 155)}
B = {pg: build_b(pg) for pg in PAGES}
DUPOF = {}
for r in rows:
    for h in r.get('heads') or []:
        if h.get('dup_of'):
            DUPOF[h['file']] = h['dup_of']
by_page = defaultdict(list)
for m in D:
    by_page[m['page']].append(m)
made = []
for pg in PAGES:
    im = Image.open(B[pg]['file']).convert('RGB')
    W, Hp = im.size
    sc = min(2.0, 1100 / W)
    im = im.resize((int(W * sc), int(Hp * sc)), Image.LANCZOS)
    W2, H2 = im.size
    d = ImageDraw.Draw(im)
    fL, fS, fT = font(24, True), font(19), font(17)
    # ① 头框
    hl = sorted(HEADS[pg], key=lambda h: (h['cy'], h['cx']))
    for i, h in enumerate(hl, 1):
        h['tag'] = 'h%d' % i
        # 归属：哪些人物框把该头中心包在里面
        h['owners'] = [m.get('ref') for m in by_page[pg]
                       if m.get('bbox') and m['bbox'][0] <= h['cx'] <= m['bbox'][2]
                       and m['bbox'][1] <= h['cy'] <= m['bbox'][3]]
        x0, y0 = h['box'][0] / 1000 * W2, h['box'][1] / 1000 * H2
        x1, y1 = (h['box'][0] + h['box'][2]) / 1000 * W2, (h['box'][1] + h['box'][3]) / 1000 * H2
        nm, why, ok = head_verdict(h)
        col = (30, 110, 200) if ok else (150, 30, 160)
        d.rectangle([x0, y0, x1, y1], outline=col, width=3)
        owner = ('→' + '/'.join(h['owners'])) if h['owners'] else '→无p'
        lab = '%s %s %s' % (h['tag'], nm if nm else '未认出', owner)
        d.rectangle([x0, max(0, y0 - 24), x0 + 11 * len(lab) + 8, max(24, y0)], fill=col)
        d.text((x0 + 4, max(0, y0 - 23)), lab, font=fT, fill=(255, 255, 255))
    # ② 人物框 + ③ 连线
    for m in by_page[pg]:
        bb = m.get('bbox')
        if not bb:
            continue
        x0, y0 = bb[0] / 1000 * W2, bb[1] / 1000 * H2
        x1, y1 = bb[2] / 1000 * W2, bb[3] / 1000 * H2
        lab = m.get('label') or '未认出'
        col = _COLMAP.get(m.get('label_col') or 'gray', (140, 145, 155))
        if m.get('head_match'):
            hm2 = DUPOF.get(m['head_match'], m['head_match'])
            hh = next((h for h in hl if h['file'] == hm2), None)
            if hh:
                hx, hy = hh['cx'] / 1000 * W2, hh['cy'] / 1000 * H2
                d.line([(x0 + 6, y0 + 6), (hx, hy)], fill=col, width=2)
                d.ellipse([hx - 4, hy - 4, hx + 4, hy + 4], fill=col)
        d.rectangle([x0, y0, x1, y1], outline=col, width=4)
        tag = (m.get('ref') or '?') + '=' + lab
        if m.get('head_match'):
            hm2 = DUPOF.get(m['head_match'], m['head_match'])
            hh = next((h for h in hl if h['file'] == hm2), None)
            if hh:
                tag += '←' + hh['tag']
        wtag = 13 * len(tag) + 10
        d.rectangle([x0, y0, x0 + wtag, y0 + 28], fill=col)
        d.text((x0 + 5, y0 + 3), tag, font=fL, fill=(255, 255, 255))
    # ④ 底部清单
    txt = ['【p%04d  %s】场景 %s·%s ｜ 头框 %d 个，其中认出 %d 个'
           % (pg, B[pg]['chapter'], C[pg].get('place'), C[pg].get('time'), len(hl),
              sum(1 for h in hl if head_verdict(h)[0])),
           '── 重复头已剔除 %d 个（标记 dup_of，未删文件）' % sum(1 for r in rows if r['page']==pg for h in (r.get('heads') or []) if h.get('dup_of')),
           '── 头框清单 ' + ' ｜ '.join(
               '%s:%s(属%s)' % (h['tag'], (head_verdict(h)[0] or '未认出'),
                                '/'.join(h.get('owners') or []) or '无p') for h in hl),
           '── 人物框清单 ' + ' ｜ '.join(
               '%s=%s' % (m.get('ref'), (m.get('label') or '未认出')) for m in by_page[pg]),
           ] + [
           '⚠ 旧口径（按人物框裁图）的猜测**已废弃、图上不采用**：%d 人与现结论不同'
           '（明细见 d_layer.json 的 crop_char）' % sum(1 for m in by_page[pg]
                                                    if m.get('conflict'))] * (
               1 if any(m.get('conflict') for m in by_page[pg]) else 0) + [
           '※ 一个框里有多个头（身份取离头部最近的，需人工确认）：' + ' ｜ '.join(
               '%s 框内 %s' % (m.get('ref'), ','.join(h['tag'] for h in (m.get('heads_inside') or [])))
               for m in by_page[pg] if m.get('multi_head'))] * (
               1 if any(m.get('multi_head') for m in by_page[pg]) else 0)
    card = cards.get(pg) or {}
    if card.get('要旨'):
        txt.append('要旨：%s' % card['要旨'])
    spk = {x.get('no'): x.get('speaker') for x in (C[pg].get('lines') or [])}
    ref2name = {m.get('ref'): (m.get('label') or '未认出') for m in by_page[pg]}
    for p in B[pg]['panels']:
        for l in p['lines']:
            s0 = spk.get(l['no'])
            who = 'NARRATION' if s0 == 'NARRATION' else (
                '%s(%s)' % (s0, ref2name.get(s0, '?')) if s0 else '—')
            txt.append('   格%s │ %s │ %s' % (p['id'], l['text'][:30], who))
    ph = 27 * len(txt) + 22
    out = Image.new('RGB', (W2, H2 + ph), 'white')
    out.paste(im, (0, 0))
    dd = ImageDraw.Draw(out)
    dd.text((8, H2 + 6), '图例（口径A：身份只信头框）｜ 蓝框=小头框(有判定) ｜ 紫框=小头框(未过门限) ｜ '
                         '红框=人物框(身份来自头框) ｜ 橙框=人物框(擦线疑似) ｜ '
                         '灰框=人物框(未认出) ｜ 连线=人物框→它依据的头框', font=fS, fill=(90, 90, 90))
    for i, t in enumerate(txt):
        dd.text((8, H2 + 34 + i * 27), t, font=fS, fill=(20, 20, 20))
    pp = os.path.join(OUT, 'p%04d_解读框版v2.jpg' % pg)
    out.save(pp, quality=88)
    made.append(pp)
    print('  -> %s %s' % (pp, out.size))
    if pg == 957:
        cut = out.crop((0, int(H2 * 0.55), W2, out.size[1]))
        cz = os.path.join(OUT, 'p0957_下半_放大.jpg')
        cut = cut.resize((int(cut.size[0] * 1.5), int(cut.size[1] * 1.5)), Image.LANCZOS)
        cut.save(cz, quality=90)
        print('  -> 近景 %s %s' % (cz, cut.size))
print('\np957 头框判定：')
for h in sorted(HEADS[957], key=lambda h: (h['cy'], h['cx'])):
    nm, why, ok = head_verdict(h)
    print('  %-40s 页面[%.0f,%.0f,%.0f,%.0f] → %s ｜ %s' % (
        os.path.basename(h['file']), h['box'][0], h['box'][1], h['box'][2], h['box'][3],
        nm or '未认出', why))
print('\np957 人物框：')
for m in by_page[957]:
    print('  %-4s [%.0f,%.0f,%.0f,%.0f] 身份=%s 头框=%s' % (
        m.get('ref'), m['bbox'][0], m['bbox'][1], m['bbox'][2], m['bbox'][3],
        m.get('head_truth') or m.get('char') or '未认出',
        os.path.basename(m.get('head_match') or '—')))
