# -*- coding: utf-8 -*-
"""五页解读 · 完整重跑（正确流程版）
   B 台词（本地）→ C 联合判定（每页 1 次 VLM，**不吃缓存**）→ 漏格补切（本地 YOLO，0 API）
   → D 身份（ensemble 白化+三模型+逐角色分位门限；头中心落在人框内即匹配）
   → E 叙事（1 次文本，**不吃缓存**）→ F 校验 → 写盘
   输出目录 data/tmp/interp5c/（与旧 run 隔离，便于对比）
"""
import concurrent.futures as cf
import io
import json
import os
import re
import sys
import time
import types
import importlib.machinery
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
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
from PIL import Image
import vlm
import step06_heads as S06


import argparse
_ap = argparse.ArgumentParser(description='B→C→D→E→F 跑指定页并写盘')
_ap.add_argument('--outdir', default='data/tmp/interp5c')
_ap.add_argument('--pages', default='48,236,718,875,957')
_A = _ap.parse_args()
OUT = _A.outdir
PAGES = [int(x) for x in _A.pages.split(',') if x.strip()]

os.makedirs(OUT, exist_ok=True)
MODELS = [('siglip', 'google/siglip-base-patch16-224', 'data/tmp/emb_siglipbasepatch16224',
           'siglip'),
          ('clip', 'openai/clip-vit-base-patch32', 'data/tmp/emb_clipvitbasepatch32', 'clip'),
          ('dino', 'facebook/dinov2-small', 'data/tmp/emb_dinov2small', 'dino')]
T0 = time.time()
CALLS = []

idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
ocr = {json.loads(l)['page']: json.loads(l) for l in io.open('data/ocr.jsonl', encoding='utf-8')
       if l.strip()}
vlm_pages = {}
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    vlm_pages[r['file']] = r.get('vlm') or {}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
CHARS = sorted({str(p) for p in T['person']})
GATE = json.load(io.open('data/tmp/id_ens.jsonl.summary.json', encoding='utf-8'))['gate']
print('类 %s ｜ 门限 %s' % (CHARS, {c: round(v, 3) for c, v in GATE.items()}))

# ================= B 台词层（本地） =================
def norm_box(b):
    a, b2, c, d = [float(v) for v in b]
    return (a, b2, c, d) if (c > a and d > b2 and a < 600) else (a, b2, a + c, b2 + d)


B = {}
for pg in PAGES:
    rec = ocr.get(pg) or {}
    lines = []
    for i, ln in enumerate(rec.get('lines') or []):
        t = (ln.get('text') or '').strip()
        if not t:
            continue
        x0, y0, x1, y1 = norm_box(ln.get('norm') or ln.get('box') or [0, 0, 0, 0])
        lines.append({'no': i, 'text': t, 'box': [x0, y0, x1, y1], 'cy': (y0 + y1) / 2,
                      'h': max(1.0, y1 - y0)})
    pn = (vlm_pages.get(idx[pg]['file']) or {}).get('panels') or []
    panels = []
    for p in pn:
        bb = p.get('bbox')
        if not bb:
            continue
        x, y, w, h = [float(v) for v in bb]
        inside = [l for l in lines if x <= (l['box'][0] + l['box'][2]) / 2 <= x + w
                  and y <= l['cy'] <= y + h]
        inside.sort(key=lambda l: l['cy'])
        bubbles, cur = [], []
        for l in inside:
            if cur and l['cy'] - cur[-1]['cy'] > 1.2 * max(l['h'], cur[-1]['h']):
                bubbles.append(cur)
                cur = []
            cur.append(l)
        if cur:
            bubbles.append(cur)
        panels.append({'id': str(p.get('id')), 'bbox': [x, y, w, h],
                       'action': p.get('action'),
                       'lines': inside,
                       'bubbles': [{'text': ' '.join(z['text'] for z in b)} for b in bubbles]})
    B[pg] = {'file': idx[pg]['file'], 'chapter': idx[pg]['chapter'], 'panels': panels,
             'n_lines': len(lines), 'n_bubbles': sum(len(p['bubbles']) for p in panels)}
print('B 台词层：%s' % {pg: '%d格/%d气泡/%d行' % (len(B[pg]['panels']), B[pg]['n_bubbles'],
                                             B[pg]['n_lines']) for pg in PAGES})

# ================= C 联合判定（新调用，5 次） =================
C_PROMPT = """图1 是一页漫画（阅读顺序：右→左，上→下）。下面列出本页 OCR 抓到的文字行
（行号 : 文本，并给出它所在的格号）：

{ocr_block}

请输出 JSON（**只输出 JSON**）：
{{"place":"地点","time":"时间",
 "people":[{{"ref":"p1","panel":"格号","bbox":[左,上,右,下],
            "action":"此刻动作","emotion":"表情"}}],
 "lines":[{{"no":行号,"speaker":"p1","confidence":0.9}}],
 "events":[{{"subject":"p1","action":"做了什么","object":"p2 或 空"}}]}}

规则：
1. bbox 用 **0-1000 相对整页** 归一化、[左,上,右,下]；每个可见人物都要回标（远景小人也标）。
2. lines 只能引用上面出现的行号，**不要编台词**；旁白/画外音填 "NARRATION"；置信度低的宁可填 NARRATION。
3. 同一页同一个人只出现一次；ref 用 p1,p2,…
4. events 只写画面能支撑的事件，没有就给空数组。"""


def ask_page(pg):
    blk = '\n'.join('[格%s] %d : %s' % (p['id'], l['no'], l['text'])
                    for p in B[pg]['panels'] for l in p['lines'])
    if not blk.strip():
        return {'place': None, 'time': None, 'people': [], 'lines': [], 'events': []}
    txt, u = vlm.ask_img(B[pg]['file'], C_PROMPT.format(ocr_block=blk), max_tokens=2200,
                         temperature=0.02, json_only=True)
    CALLS.append(u)
    m = re.search(r'\{.*\}', txt, re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except Exception:
        try:
            from json_repair import repair_json
            d = repair_json(m.group(0), return_objects=True)
        except Exception:
            d = {}
    return d if isinstance(d, dict) else {}


C = {}
for pg in PAGES:
    C[pg] = ask_page(pg)
    print('  C p%-4d：人 %d ｜ 台词 %d ｜ %s / %s' % (pg, len(C[pg].get('people') or []),
                                                  len(C[pg].get('lines') or []),
                                                  C[pg].get('place'), C[pg].get('time')),
          flush=True)
json.dump(C, io.open(os.path.join(OUT, 'c_layer.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ================= 漏格补切（本地，0 API） =================
pan_rows = {r['page']: r for r in (json.loads(l) for l in
                                   io.open('data/panels.jsonl', encoding='utf-8') if l.strip())
            if r['page'] in PAGES}
fill_heads = []
for pg in PAGES:
    panels = [p for p in (pan_rows.get(pg, {}).get('panels') or []) if p.get('bbox')]
    outs = []
    for p in C[pg].get('people') or []:
        bb = p.get('bbox') or []
        if len(bb) != 4:
            continue
        cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
        if any(q['bbox'][0] <= cx <= q['bbox'][0] + q['bbox'][2]
               and q['bbox'][1] <= cy <= q['bbox'][1] + q['bbox'][3] for q in panels):
            continue
        outs.append((p.get('ref'), bb))
    if not outs:
        continue
    y0 = min(o[1][1] for o in outs)
    y1 = max(o[1][3] for o in outs)
    im = Image.open(idx[pg]['file']).convert('RGB')
    W, H = im.size
    crop = im.crop((0, int(y0 / 1000 * H), W, int(min(1000, y1) / 1000 * H)))
    big = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
    bw, bh = big.size
    boxes, scores = S06.detect_tiled(big, 0.25)
    kept = S06.filter_boxes(boxes, scores, bw, bh)
    print('  漏格补切 p%-4d：未覆盖带 y%.0f-%.0f，涉及 %s → 检出 %d 个'
          % (pg, y0, y1, [o[0] for o in outs], len(kept)), flush=True)
    for i, (a, b, c, d, sc) in enumerate(sorted(kept, key=lambda t: -t[4])[:5], 1):
        fp = 'chars/temp/heads_v4/%04d_9_%d.jpg' % (pg, i)
        big.crop((a, b, c, d)).save(fp, quality=93)
        gx0, gy0 = a / bw * 1000, y0 + b / bh * (min(1000, y1) - y0)
        gw, gh = (c - a) / bw * 1000, (d - b) / bh * (min(1000, y1) - y0)
        fill_heads.append({'i': i, 'bbox_page': [round(gx0, 1), round(gy0, 1), round(gw, 1),
                                                 round(gh, 1)], 'score': round(sc, 3),
                           'desc': '漏格补切（格划分未覆盖带）', 'file': fp,
                           'size': [c - a, d - b], 'src': 'page_bottom_fill', '_page': pg})
        print('      -> %s 页面[%.0f,%.0f,%.0f,%.0f] sc=%.2f'
              % (os.path.basename(fp), gx0, gy0, gw, gh, sc))

# 登记 + 三模型嵌入（维度校验，不混算）
rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]
bykey = {}
for r in rows:
    bykey[r.get('key')] = r
for h in fill_heads:
    key = '%d_9' % h['_page']
    rec = bykey.get(key)
    item = {k: v for k, v in h.items() if not k.startswith('_')}
    if rec is None:
        rec = {'key': key, 'page': h['_page'], 'panel': '9', 'n_cand': 1, 'heads': [item],
               'rejected': [], 'note': 'page_fill(格划分未覆盖带)', 'chapter': None,
               'src': 'step06_heads+page_fill', 'heads_src': 'chars/temp/heads_v4'}
        rows.append(rec)
        bykey[key] = rec
    elif not any(x['file'] == item['file'] for x in rec['heads']):
        rec['heads'].append(item)
rows.sort(key=lambda r: (int(r['page']), str(r['panel'])))
with io.open('data/heads_v4.jsonl', 'w', encoding='utf-8') as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('补切头 %d 个已登记（记录 %d 格）' % (len(fill_heads), len(rows)))


def to_vec(v):
    if torch.is_tensor(v):
        return v
    for at in ('pooler_output', 'image_embeds', 'last_hidden_state'):
        t = getattr(v, at, None)
        if torch.is_tensor(t):
            return t[:, 0] if (at == 'last_hidden_state' and t.dim() == 3) else t
    raise RuntimeError('取不到嵌入')


from transformers import AutoProcessor, SiglipModel, CLIPModel, AutoModel
ENC = {}
for mk, mid, pre, kind in MODELS:
    proc = AutoProcessor.from_pretrained(mid)
    model = CLIPModel.from_pretrained(mid) if kind == 'clip' else (
        AutoModel.from_pretrained(mid) if kind == 'dino' else SiglipModel.from_pretrained(mid))
    model.eval()
    ENC[mk] = (proc, model, kind)
files_new = [h['file'] for h in fill_heads]
if files_new:
    for mk, mid, pre, kind in MODELS:
        fs = json.load(io.open(pre + '.json', encoding='utf-8'))
        todo = [f for f in files_new if f not in set(fs)]
        if not todo:
            continue
        proc, model, kind2 = ENC[mk]
        imgs = [Image.open(p).convert('RGB') for p in todo]
        inp = proc(images=imgs, return_tensors='pt')
        with torch.no_grad():
            v = to_vec(model.get_image_features(**inp)) if kind2 != 'dino' else \
                to_vec(model(**inp))
        v = (v / v.norm(dim=-1, keepdim=True)).numpy().astype('float32')
        H_old = np.load(pre + '.npy').astype('float32')
        if H_old.shape[1] != v.shape[1]:
            print('  ⚠️ %s 维度不符 → 跳过' % mk)
            continue
        np.save(pre + '.npy', np.vstack([H_old, v]))
        json.dump(list(fs) + todo, io.open(pre + '.json', 'w', encoding='utf-8'),
                  ensure_ascii=False)
        print('  %-6s 补算 %d 张' % (mk, len(todo)))

# ================= D 身份（ensemble + 头中心落在人框内） =================
ANCH = {}
for mk, mid, pre, kind in MODELS:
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
    ANCH[mk] = {'A': A, 'cls': cls, 'stat': stat, 'mu': mu, 'Wm': Wm, 'fs': fs}


def ens_scores(qimg, mk):
    proc, model, kind = ENC[mk]
    inp = proc(images=[qimg], return_tensors='pt')
    with torch.no_grad():
        v = to_vec(model.get_image_features(**inp)) if kind != 'dino' else to_vec(model(**inp))
    v = (v / v.norm(dim=-1, keepdim=True)).numpy().astype('float32')[0]
    d = ANCH[mk]
    q = (v.reshape(1, -1) - d['mu']) @ d['Wm']
    q = q[0] / (np.linalg.norm(q[0]) + 1e-9)
    out = {}
    for c in CHARS:
        if len(d['cls'][c]) == 0:
            out[c] = -9e9
            continue
        top = float(np.sort(d['A'][d['cls'][c]] @ q)[-3:].mean())
        mu, sd = d['stat'][c]
        out[c] = (top - mu) / sd
    return out


meta = []
for pg in PAGES:
    im = Image.open(idx[pg]['file']).convert('RGB')
    W, H = im.size
    for p in C[pg].get('people') or []:
        bb = p.get('bbox') or []
        if len(bb) != 4:
            continue
        x0, y0, x1, y1 = [float(v) for v in bb]
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        if x1 - x0 < 8 or y1 - y0 < 8:
            meta.append({'page': pg, 'ref': p.get('ref'), 'bbox': bb, 'char': None,
                         'note': 'bbox 无效'})
            continue
        crop = im.crop((int(x0 / 1000 * W), int(y0 / 1000 * H), int(x1 / 1000 * W),
                        int(y1 / 1000 * H)))
        meta.append({'page': pg, 'ref': p.get('ref'), 'bbox': [x0, y0, x1, y1],
                     'panel': p.get('panel'), 'action': p.get('action'),
                     'emotion': p.get('emotion'), 'char': None, '_crop': crop})
for m in meta:
    if '_crop' not in m:
        continue
    zs = [ens_scores(m['_crop'], mk) for mk in ANCH]
    z = {c: float(np.mean([zi[c] for zi in zs])) for c in CHARS}
    best = max(z, key=z.get)
    m['best'] = best
    m['score'] = round(z[best], 3)
    m['z_all'] = {c: round(v, 2) for c, v in sorted(z.items(), key=lambda t: -t[1])}
    if z[best] >= GATE[best]:
        m['char'] = best
    m.pop('_crop', None)

# 头框（页面坐标，含补切）+ ensemble 判定
head_pg = defaultdict(list)
for r in rows:
    if r['page'] not in PAGES:
        continue
    pbox = None
    for p in (pan_rows.get(r['page'], {}).get('panels') or []):
        if str(p.get('id')) == str(r['panel']) and p.get('bbox'):
            pbox = [float(v) for v in p['bbox']]
    for h in r.get('heads') or []:
        bp = h.get('bbox_page')
        if bp:
            gx0, gy0, gx1, gy1 = bp[0], bp[1], bp[0] + bp[2], bp[1] + bp[3]
        elif pbox and (h.get('bbox_in_panel') or h.get('bbox_px') or h.get('bbox')):
            bb = h.get('bbox_in_panel')
            if bb:
                nx0, ny0, nx1, ny1 = [float(v) for v in bb]
            else:
                im0 = Image.open(idx[r['page']]['file'])
                W0, H0 = im0.size
                pw, ph = pbox[2] / 1000 * W0 * 3, pbox[3] / 1000 * H0 * 3
                b2 = h.get('bbox_px') or h.get('bbox')
                nx0, ny0, nx1, ny1 = (b2[0] / pw * 1000, b2[1] / ph * 1000,
                                      (b2[0] + b2[2]) / pw * 1000,
                                      (b2[1] + b2[3]) / ph * 1000)
            gx0 = pbox[0] + nx0 / 1000 * pbox[2]
            gy0 = pbox[1] + ny0 / 1000 * pbox[3]
            gx1 = pbox[0] + nx1 / 1000 * pbox[2]
            gy1 = pbox[1] + ny1 / 1000 * pbox[3]
        else:
            continue
        head_pg[r['page']].append({'file': h['file'], 'desc': h.get('desc'),
                                   'cx': (gx0 + gx1) / 2, 'cy': (gy0 + gy1) / 2,
                                   'truth': ident.get(h['file'])})
# 新补切头的 ensemble 判定（就地算，不入库到 id_ens）
for pg in PAGES:
    for h in head_pg[pg]:
        if h['truth']:
            h['ens_char'] = h['truth']
            h['ens_txt'] = '真值表'
            continue
        try:
            crop = Image.open(h['file']).convert('RGB')
        except Exception:
            h['ens_char'], h['ens_txt'] = None, '无图'
            continue
        zs = [ens_scores(crop, mk) for mk in ANCH]
        z = {c: float(np.mean([zi[c] for zi in zs])) for c in CHARS}
        b = max(z, key=z.get)
        h['ens_best'] = b
        h['ens_score'] = round(z[b], 3)
        h['ens_decision'] = 'known' if z[b] >= GATE[b] else 'unknown'
        h['ens_char'] = b if h['ens_decision'] == 'known' else None
        h['ens_txt'] = '%s %s %.2f' % (b, h['ens_decision'], z[b])

D2 = D2id = 0
for m in meta:
    if not m.get('bbox'):
        continue
    bx0, by0, bx1, by1 = m['bbox']
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
    tcx, tcy = cx, by0 + 0.25 * (by1 - by0)
    best, bd, how = None, 9e9, None
    for h in head_pg.get(m['page'], []):
        if bx0 <= h['cx'] <= bx1 and by0 <= h['cy'] <= by1:
            d0 = ((h['cx'] - tcx) ** 2 + (h['cy'] - tcy) ** 2) ** 0.5
            if d0 < bd:
                best, bd, how = h, d0, 'inbox'
    if best is None:
        for h in head_pg.get(m['page'], []):
            d0 = ((h['cx'] - cx) ** 2 + (h['cy'] - cy) ** 2) ** 0.5
            if d0 < bd:
                best, bd, how = h, d0, 'near'
        if best is not None and bd > 90:
            best = None
    if best:
        m['head_match'] = best['file']
        m['head_dist'] = round(bd, 1)
        m['head_how'] = how
        m['head_truth'] = best.get('ens_char')
        m['head_ens'] = best.get('ens_txt')
        D2 += 1
        if best.get('ens_char'):
            D2id += 1
json.dump(meta, io.open(os.path.join(OUT, 'd_layer.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
n5 = sum(1 for m in meta if m.get('char'))
print('\nD1′（C 框裁图→集成）：%d/%d 判出 %s' % (n5, len(meta),
                                           dict(Counter(m['char'] for m in meta
                                                        if m.get('char')))))
print('D2′（对头框，含补切）：匹配 %d/%d ｜ 拿到身份 %d' % (D2, len(meta), D2id))

# ================= E 叙事（新调用，1 次） =================
def compact(pg):
    c = C[pg]
    return {'page': pg, 'chapter': B[pg]['chapter'], 'place': c.get('place'),
            'time': c.get('time'),
            'people': [{'ref': p['ref'], 'panel': p.get('panel'), 'action': p.get('action'),
                        'emotion': p.get('emotion')} for p in (c.get('people') or [])[:12]],
            'lines': [{'text': next((l['text'] for pa in B[pg]['panels'] for l in pa['lines']
                                     if l['no'] == x.get('no')), ''),
                       'speaker': x.get('speaker')} for x in (c.get('lines') or [])[:20]],
            'events': c.get('events') or []}


E_PROMPT = """下面是漫画 5 页的机器结构化结果（JSON 数组）。每页来自不同的章，**不要编造跨页情节**。

{data}

请为**每一页**写一张剧情卡，输出 JSON（四个字段一个都不能少）：
{{"cards":[{{"page":48,"场景":"地点·时间","要旨":"一到两句话（谁做了什么、结果如何），≤60字",
           "在场":"角色名或人物记号","关键词":["…","…"]}}]}}

要求：只依据上面的结构化结果；"要旨"必须填写；每页一张卡；只输出 JSON。"""
etxt, eu = vlm.ask_text(E_PROMPT.format(data=json.dumps([compact(p) for p in PAGES],
                                                       ensure_ascii=False, indent=1)),
                        max_tokens=1600, temperature=0.3, json_only=True)
CALLS.append(eu)
m2 = re.search(r'\{.*\}', etxt, re.S)
try:
    E = json.loads(m2.group(0)) if m2 else {}
except Exception:
    E = {}
json.dump(E, io.open(os.path.join(OUT, 'e_layer.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('E 叙事：%d 张剧情卡' % len(E.get('cards') or []))

# ================= F 校验 =================
conf = []
for pg in PAGES:
    c = C[pg]
    refs = {p.get('ref') for p in (c.get('people') or [])}
    for x in (c.get('lines') or []):
        sp = x.get('speaker')
        if sp and sp not in refs and sp != 'NARRATION':
            conf.append({'page': pg, 'type': '说话人不在人物表', 'detail': '%s←行%s'
                         % (sp, x.get('no'))})
    for p in (c.get('people') or []):
        if not p.get('bbox'):
            conf.append({'page': pg, 'type': '人物缺 bbox', 'detail': p.get('ref')})
    lines = {l['no'] for p in B[pg]['panels'] for l in p['lines']}
    for x in (c.get('lines') or []):
        if x.get('no') not in lines:
            conf.append({'page': pg, 'type': '台词行号越界', 'detail': str(x.get('no'))})
json.dump(conf, io.open(os.path.join(OUT, 'conflicts.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

n_people = len(meta)
n_bbox = sum(1 for m in meta if m.get('bbox'))
n_lines_c = sum(len(C[pg].get('lines') or []) for pg in PAGES)
n_attr = sum(1 for pg in PAGES for x in (C[pg].get('lines') or []) if x.get('speaker'))
stat = {'pages': PAGES, 'calls': len(CALLS), 'seconds': round(time.time() - T0, 1),
        'B_lines': sum(B[pg]['n_lines'] for pg in PAGES),
        'B_bubbles': sum(B[pg]['n_bubbles'] for pg in PAGES),
        'C_people': n_people, 'C_people_with_bbox': n_bbox,
        'bbox_rate': round(100 * n_bbox / max(1, n_people), 1),
        'C_lines': n_lines_c, 'C_lines_attributed': n_attr,
        'attr_rate': round(100 * n_attr / max(1, n_lines_c), 1),
        'D1_opt_linked': n5, 'D1_opt_rate': round(100 * n5 / max(1, n_people), 1),
        'D2_opt_matched': D2, 'D2_opt_with_identity': D2id,
        'D2_rate': round(100 * D2 / max(1, n_people), 1),
        'D2_rate_identity': round(100 * D2id / max(1, n_people), 1),
        'fill_heads': len(fill_heads), 'scorer': 'ensemble/quantile',
        'F_conflicts': len(conf),
        'D_prev': {'D1_linked': 3, 'D2_matched': 25, 'D2_with_identity': 10}}
json.dump(stat, io.open(os.path.join(OUT, 'stat.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n=== 汇总（%d 次调用 / %.0f 秒）===' % (stat['calls'], stat['seconds']))
for k in ('B_lines', 'B_bubbles', 'C_people', 'bbox_rate', 'C_lines', 'attr_rate',
          'D1_opt_linked', 'D2_opt_matched', 'D2_opt_with_identity', 'fill_heads',
          'F_conflicts'):
    print('  %-20s %s' % (k, stat[k]))
print('-> %s' % OUT)
