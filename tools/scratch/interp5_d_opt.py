# -*- coding: utf-8 -*-
"""D 层（优化版）：用 step06b 的 ensemble 口径（白化 + 三模型 + 逐角色分位门限）重判身份。

D1' 按 C 层人物框裁图 → 三模型白化 z → 逐角色门限（旧版：SigLIP 原始 top3 τ=0.90）
D2' 把 C 的人物框与**该页权威头框**最近中心匹配 → 直接读该头的 ensemble 判定
     （旧版：读真值表/旧 step06b 判定）
「未知角色」现在是一个可判的类 → 匹配到被判为未知角色的头时，答案就是"未知角色"。
输出 data/tmp/interp5/d_layer.json（覆盖）+ d_layer_prev.json（留存）+ stat.json 更新
"""
import io
import json
import os
import sys
import types
import importlib.machinery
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
from PIL import Image
from transformers import AutoProcessor, SiglipModel

OUT = 'data/tmp/interp5'
PAGES = [48, 236, 718, 875, 957]
MODELS = [('siglip', 'google/siglip-base-patch16-224', 768),
          ('clip', 'openai/clip-vit-base-patch32', 512),
          ('dino', 'facebook/dinov2-small', 384)]

# ---------- 载入：C 层、真值表、权威头记录、ensemble 判定 ----------
C = {int(k): v for k, v in json.load(io.open(os.path.join(OUT, 'c_layer.json'),
                                            encoding='utf-8')).items()}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
CHARS = sorted({str(p) for p in T['person']})
ENS = {}
for l in io.open('data/tmp/id_ens.jsonl', encoding='utf-8'):
    r = json.loads(l)
    ENS[r['file']] = r
GATE = json.load(io.open('data/tmp/id_ens.jsonl.summary.json', encoding='utf-8'))['gate']
print('类 %s ｜ 门限 %s' % (CHARS, {c: round(v, 3) for c, v in GATE.items()}))
print('ensemble 判定覆盖 %d 张头图' % len(ENS))

# ---------- 三模型编码器（用于给 C 层人物框裁图算嵌入）----------
ENC = {}
for mk, mid, dim in MODELS:
    try:
        proc = AutoProcessor.from_pretrained(mid)
        if mk == 'clip':
            from transformers import CLIPModel
            model = CLIPModel.from_pretrained(mid)
            kind = 'clip'
        elif mk == 'dino':
            from transformers import AutoModel
            model = AutoModel.from_pretrained(mid)
            kind = 'dino'
        else:
            model = SiglipModel.from_pretrained(mid)
            kind = 'siglip'
        model.eval()
        ENC[mk] = (proc, model, kind, dim)
        print('  %-6s 编码器就绪（%d 维）' % (mk, dim))
    except Exception as e:
        print('  ⚠️ %s 编码器不可用（%s）→ 集成只用其余模型' % (mk, str(e)[:60]))


def _to_vec(v):
    """把各种模型的输出统一成图像嵌入张量。"""
    if torch.is_tensor(v):
        return v
    for attr in ('pooler_output', 'image_embeds', 'last_hidden_state'):
        t = getattr(v, attr, None)
        if torch.is_tensor(t):
            return t[:, 0] if (attr == 'last_hidden_state' and t.dim() == 3) else t
    raise RuntimeError('无法从 %s 取嵌入' % type(v))


def embed(imgs, mk):
    proc, model, kind, dim = ENC[mk]
    out = []
    for i in range(0, len(imgs), 8):
        inp = proc(images=imgs[i:i + 8], return_tensors='pt')
        with torch.no_grad():
            if kind == 'clip':
                v = _to_vec(model.get_image_features(**inp))
            elif kind == 'dino':
                v = _to_vec(model(**inp))
            else:
                v = _to_vec(model.get_image_features(**inp))
        out.append((v / v.norm(dim=-1, keepdim=True)).numpy().astype('float32'))
    return np.vstack(out)


# ---------- 各模型的锚点矩阵（与 step06b 同法白化）----------
ANCH = {}
for mk, mid, dim in MODELS:
    if mk not in ENC:
        continue
    p = 'data/tmp/emb_%s' % {'siglip': 'siglipbasepatch16224',
                             'clip': 'clipvitbasepatch32', 'dino': 'dinov2small'}[mk]
    fs = json.load(io.open(p + '.json', encoding='utf-8'))
    H = np.load(p + '.npy').astype('float32')
    H = H / (np.linalg.norm(H, axis=1, keepdims=True) + 1e-9)
    mu = H.mean(0, keepdims=True)
    Xc = H - mu
    U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
    Wm = (Vt[:256] / (S[:256, None] / np.sqrt(len(Xc)) + 1e-9)).T
    A = Xc @ Wm
    A = A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
    fidx = {f: i for i, f in enumerate(fs)}
    cls_idx = {c: np.array([fidx[f] for f in fs if ident.get(f) == c]) for c in CHARS}
    # 类内负样本分布（用于 z）
    stat = {}
    for c in CHARS:
        if len(cls_idx[c]) == 0:
            stat[c] = (0.0, 1.0)
            continue
        negs = []
        for f in fs:
            if ident.get(f) == c:
                continue
            V = A[cls_idx[c]] @ A[fidx[f]]
            negs.append(float(np.sort(V)[-3:].mean()))
        stat[c] = (float(np.mean(negs)), float(np.std(negs) + 1e-9))
    ANCH[mk] = {'A': A, 'cls': cls_idx, 'stat': stat, 'mu': mu, 'Wm': Wm}


def ens_scores(qvec, mk):
    """该模型下 query 对各类的 z（查询要走与锚点相同的白化）"""
    d = ANCH[mk]
    q = (qvec.reshape(1, -1) - d['mu']) @ d['Wm']
    q = q[0] / (np.linalg.norm(q[0]) + 1e-9)
    z = {}
    for c in CHARS:
        if len(d['cls'][c]) == 0:
            z[c] = -9e9
            continue
        top = float(np.sort(d['A'][d['cls'][c]] @ q)[-3:].mean())
        mu, sd = d['stat'][c]
        z[c] = (top - mu) / sd
    return z


# ---------- D1'：C 层人物框裁图 → 集成判定 ----------
meta = []
for pg in PAGES:
    im = Image.open(next(e['file'] for e in json.load(
        io.open('data/index.json', encoding='utf-8'))['entries'] if e['page'] == pg)).convert('RGB')
    for p in C[pg].get('people') or []:
        bb = p.get('bbox') or []
        if len(bb) != 4:
            continue
        x0, y0, x1, y1 = [float(v) for v in bb]
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        W, Hp = im.size
        if x1 - x0 < 8 or y1 - y0 < 8:
            meta.append({'page': pg, 'ref': p.get('ref'), 'bbox': bb, 'char': None,
                         'note': 'bbox 无效'})
            continue
        crop = im.crop((int(x0 / 1000 * W), int(y0 / 1000 * Hp),
                        int(x1 / 1000 * W), int(y1 / 1000 * Hp)))
        meta.append({'page': pg, 'ref': p.get('ref'), 'bbox': [x0, y0, x1, y1],
                     'panel': p.get('panel'), 'action': p.get('action'),
                     'emotion': p.get('emotion'), 'char': None, '_crop': crop})
crops = [m['_crop'] for m in meta if '_crop' in m]
Q = {}
for mk in ANCH:
    Q[mk] = embed(crops, mk)
qi = 0
for m in meta:
    if '_crop' not in m:
        continue
    zs = [ens_scores(Q[mk][qi], mk) for mk in ANCH]
    qi += 1
    z = {c: float(np.mean([zs_i[c] for zs_i in zs])) for c in CHARS}
    best = max(z, key=z.get)
    m['best'] = best
    m['score'] = round(z[best], 3)
    m['z_all'] = {c: round(v, 2) for c, v in sorted(z.items(), key=lambda t: -t[1])}
    if z[best] >= GATE[best]:
        m['char'] = best
    m.pop('_crop', None)

# ---------- D2'：与权威头框匹配 → 读该头的 ensemble 判定 ----------
rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]
pan_pages = {r['page']: r for r in [json.loads(l) for l in
                                   io.open('data/panels.jsonl', encoding='utf-8') if l.strip()]
             if r['page'] in PAGES}
head_pg = defaultdict(list)
for r in rows:
    if r['page'] not in PAGES:
        continue
    pbox = None
    for p in (pan_pages.get(r['page'], {}).get('panels') or []):
        if str(p.get('id')) == str(r['panel']) and p.get('bbox'):
            pbox = [float(v) for v in p['bbox']]
    for h in r['heads']:
        bp = h.get('bbox_page')
        if bp:
            gx0, gy0, gx1, gy1 = bp[0], bp[1], bp[0] + bp[2], bp[1] + bp[3]
        elif pbox and (h.get('bbox_in_panel') or h.get('bbox_px') or h.get('bbox')):
            bb = h.get('bbox_in_panel')
            if bb:
                nx0, ny0, nx1, ny1 = [float(v) for v in bb]
            else:
                im0 = Image.open(next(e['file'] for e in json.load(
                    io.open('data/index.json', encoding='utf-8'))['entries']
                    if e['page'] == r['page']))
                W0, H0 = im0.size
                pw, ph = pbox[2] / 1000 * W0 * 3, pbox[3] / 1000 * H0 * 3
                b2 = h.get('bbox_px') or h.get('bbox')
                nx0, ny0, nx1, ny1 = (b2[0] / pw * 1000, b2[1] / ph * 1000,
                                      b2[2] / pw * 1000, b2[3] / ph * 1000)
            gx0 = pbox[0] + nx0 / 1000 * pbox[2]
            gy0 = pbox[1] + ny0 / 1000 * pbox[3]
            gx1 = pbox[0] + nx1 / 1000 * pbox[2]
            gy1 = pbox[1] + ny1 / 1000 * pbox[3]
        else:
            continue
        e = ENS.get(h['file'], {})
        head_pg[r['page']].append({
            'file': h['file'], 'desc': h.get('desc'),
            'cx': (gx0 + gx1) / 2, 'cy': (gy0 + gy1) / 2,
            'ens_char': e.get('char') if e.get('decision') == 'known' else None,
            'ens_best': e.get('best'), 'ens_score': e.get('score'),
            'ens_decision': e.get('decision'), 'truth': ident.get(h['file'])})
D2 = 0
D2id = 0
for m in meta:
    if not m.get('bbox'):
        continue
    bx0, by0, bx1, by1 = m['bbox']
    cx = (bx0 + bx1) / 2
    cy = (by0 + by1) / 2
    top_cx, top_cy = cx, by0 + 0.25 * (by1 - by0)      # 人框上部中心（头通常在这）
    best, bd, how = None, 9e9, None
    for h in head_pg.get(m['page'], []):
        # ① 头中心落在人框内 → 优先（取离"人框上部中心"最近的）
        if bx0 <= h['cx'] <= bx1 and by0 <= h['cy'] <= by1:
            d0 = ((h['cx'] - top_cx) ** 2 + (h['cy'] - top_cy) ** 2) ** 0.5
            if d0 < bd:
                best, bd, how = h, d0, 'inbox'
    if best is None:                                    # ② 否则退回最近中心 ≤90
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
        m['head_truth'] = best.get('ens_char') or best.get('truth')
        m['head_desc'] = best.get('desc')
        m['head_ens'] = '%s %s %.2f' % (best.get('ens_best'), best.get('ens_decision'),
                                        best.get('ens_score') or 0)
        D2 += 1
        if best.get('ens_char') or best.get('truth'):
            D2id += 1
json.dump(meta, io.open(os.path.join(OUT, 'd_layer.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

n5 = sum(1 for m in meta if m.get('char') and m['char'] in CHARS[:])
cnt = Counter(m['char'] for m in meta if m.get('char'))
print('\n=== D1′（C 框裁图 → 集成口径）===')
print('  %d 人 → 判出 %d（%s）' % (len(meta), n5, dict(cnt)))
print('=== D2′（对权威头框，身份来自 ensemble 判定）===')
print('  匹配到该页头框 %d / %d ｜ 其中拿到身份 %d' % (D2, len(meta), D2id))
tr = [m for m in meta if m.get('head_truth')]
for m in tr:
    print('    %-4s p%-4d 头 %-14s → %s（%s）' % (m.get('ref'), m['page'],
                                                os.path.basename(m.get('head_match') or ''),
                                                m.get('head_truth'), m.get('head_ens')))

st = json.load(io.open(os.path.join(OUT, 'stat.json'), encoding='utf-8'))
prev = {'D1_linked': st.get('D1_linked'), 'D2_matched': st.get('D2_matched'),
        'D2_with_identity': st.get('D2_with_identity')}
st.update({'D1_opt_linked': n5, 'D1_opt_rate': round(100 * n5 / max(1, len(meta)), 1),
           'D2_opt_matched': D2, 'D2_opt_with_identity': D2id,
           'D_prev': prev, 'scorer': 'ensemble/quantile'})
json.dump(st, io.open(os.path.join(OUT, 'stat.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n旧口径：D1 %s/60 ｜ D2 匹配 %s、有身份 %s' % (prev['D1_linked'], prev['D2_matched'],
                                                prev['D2_with_identity']))
print('新口径：D1′ %d/60 ｜ D2′ 匹配 %d、有身份 %d' % (n5, D2, D2id))
