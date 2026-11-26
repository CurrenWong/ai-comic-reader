# -*- coding: utf-8 -*-
"""D 层 v3：修正阈值搜索 + 允许「其他未知角色」。
关键：库里只标了 5 个角色 → 最近邻永远能落到这 5 个之一，
所以「是不是这五人」只能靠【绝对分数 τ】+【与第二名的差距 δ】来表达不确定。
留一扫描出 τ/δ 的精度-召回表，挑高精度操作点；印像框上直接写 ref → 身份(分数) 或 其他未知角色。
"""
import io
import json
import os
import sys
import types
import importlib.machinery
import zipfile
from collections import Counter, defaultdict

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

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/pilot5'
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy')
hidx = {f: i for i, f in enumerate(hf)}
ident = {}
for p, v in T['person'].items():
    for e in v['entries']:
        ident[e['file']] = p
anchors = [(e['file'], p, hidx[e['file']]) for p, v in T['person'].items()
           for e in v['entries'] if e['file'] in hidx]
KNOWN = sorted(set(p for _, p, _ in anchors))
OTHER = '其他未知角色'


def label_of_head(j, exclude_file=None):
    nn = hf[j]
    if exclude_file and nn == exclude_file:
        return None, 0.0, ''
    if nn in ident:
        return ident[nn], 0.0, '直连 ' + os.path.basename(nn)
    pos = [k for k, (ff, _, _) in enumerate(anchors) if exclude_file is None or ff != exclude_file]
    if not pos:
        return None, 0.0, ''
    pool = np.array([anchors[k][2] for k in pos])
    pnames = np.array([anchors[k][1] for k in pos])
    s2 = H[j] @ H[pool].T
    k = int(np.argmax(s2))
    return pnames[k], float(s2[k]), '传播 %s→%s' % (os.path.basename(nn),
                                                 os.path.basename(hf[pool[k]]))


def cands_for(qvec, qfile=None, topk=8):
    s = H @ qvec
    order = np.argsort(-s)
    best = {}
    for j in order[:topk]:
        if qfile and hf[j] == qfile:
            continue
        nm, sc2, why = label_of_head(int(j), exclude_file=qfile)
        if nm is None:
            continue
        sc = float(sc2) if sc2 > 0 else float(s[j])
        cur = best.get(nm)
        if cur is None or sc > cur[0]:
            best[nm] = (sc, why)
    return sorted(((k, v[0], v[1]) for k, v in best.items()), key=lambda x: -x[1])


def decide(cands, tau, delta):
    if not cands:
        return OTHER, 0.0, 0.0, ''
    nm, sc, why = cands[0]
    second = cands[1][1] if len(cands) > 1 else 0.0
    mg = sc - second
    if sc >= tau and mg >= delta:
        return nm, sc, mg, why
    return OTHER, sc, mg, why


# ---------- 留一：算 τ/δ 表 ----------
rows = []
for f, p, i in anchors:
    rows.append((p, cands_for(H[i], qfile=f)))
print('=== 留一 τ/δ 表（229 条真值）===')
print('   τ    δ    命名数  正确   精度   召回')
table = []
for tau in [0.70, 0.75, 0.78, 0.80, 0.82, 0.84, 0.86, 0.88, 0.90]:
    for delta in [0.0, 0.01, 0.02, 0.03, 0.05]:
        named = correct = 0
        for p, cands in rows:
            nm, sc, mg, _ = decide(cands, tau, delta)
            if nm != OTHER:
                named += 1
                correct += (nm == p)
        prec = correct / named if named else 0
        rec = correct / len(rows)
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
        table.append((tau, delta, named, correct, prec, rec, f1))
        print('  %.2f  %.2f   %4d  %4d  %.1f%%  %.1f%%' %
              (tau, delta, named, correct, 100 * prec, 100 * rec))
cands_rule = [t for t in table if t[4] >= 0.97]
pick = max(cands_rule, key=lambda t: (t[6], t[5])) if cands_rule else \
    max(table, key=lambda t: (t[4] >= 0.95, t[6]))
TAU, DELTA = pick[0], pick[1]
print('\n选定规则：τ=%.2f δ=%.2f → 精度 %.1f%% 召回 %.1f%%（命名 %d/%d）'
      % (TAU, DELTA, 100 * pick[4], 100 * pick[5], pick[2], len(rows)))

# ---------- 应用到 P0-5 的 79 个人物 ----------
proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
model = SiglipModel.from_pretrained('google/siglip-base-patch16-224')
model.eval()
FIN = json.load(io.open(os.path.join(OUT, 'final.json'), encoding='utf-8'))


def embed(imgs):
    inp = proc(images=images_fix(imgs), return_tensors='pt')
    with torch.no_grad():
        v = model.get_image_features(**inp)
        if not torch.is_tensor(v):
            v = v.pooler_output
    v = v / v.norm(dim=-1, keepdim=True)
    return v.numpy().astype('float32')


def images_fix(imgs):
    return imgs


imgs, metas = [], []
for r in FIN:
    for p in r['persons']:
        imgs.append(Image.open(p['head_path']).convert('RGB'))
        metas.append(p)
emb = embed(imgs)
stat = Counter()
dist = Counter()
for p, v in zip(metas, emb):
    cands = cands_for(v)
    nm, sc, mg, why = decide(cands, TAU, DELTA)
    p['final_name'] = nm
    p['final_sim'] = round(sc, 3)
    p['final_margin'] = round(mg, 3)
    p['final_cands'] = [(c[0], round(c[1], 3)) for c in cands[:3]]
    p['final_why'] = why
    stat['人物'] += 1
    if nm == OTHER:
        stat[OTHER] += 1
    else:
        stat['已命名'] += 1
        dist[nm] += 1
    for r in FIN:
        for ln in r['lines']:
            if ln.get('speaker_ref') == p['ref'] and ln.get('panel') == p['panel']:
                ln['speaker_final'] = nm
print('\n=== P0-5（τ=%.2f δ=%.2f）===' % (TAU, DELTA))
for k, v in stat.items():
    print('  %-14s %d' % (k, v))
print('  命名分布：%s' % dict(dist))
for r in FIN:
    nu = sum(1 for x in r['lines'] if x.get('speaker_final') == OTHER)
    print('  %s：人物 %d，台词 %d，其中说话人=其他未知 %d'
          % (r['tag'], len(r['persons']), len(r['lines']), nu))

# ---------- 印像 v4：框上直接写 ref → 身份(分数) 或 其他未知角色 ----------
def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_lab, f_tag, f_s = font(21, True), font(17, True), font(14)
sheets = []
for r in FIN:
    crops, meta = r['crops'], r['panels_meta']
    vm = {str(p.get('panel')): p for p in (r['vlm'].get('panels') or [])}
    cols, cw, ch = 2, 720, 500
    rowsn = (len(crops) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cw, rowsn * ch + 66), 'white')
    d = ImageDraw.Draw(sheet)
    d.text((10, 10), '%s  p%04d  焦点=%s  格%d 人%d 台词%d'
           % (r['tag'], r['page'], r['focus'], len(crops), len(r['persons']),
              len(r['lines'])), font=f_lab, fill='black')
    d.text((10, 40), '红框=已识别到这五人之一；灰框=其他未知角色。框上白底标签：'
           'ref → 身份(相似度)。下方：谁说了什么 + 候选', font=f_s,
           fill=(110, 120, 132))
    for pi, crop in enumerate(crops, 1):
        rr, cc = (pi - 1) // cols, (pi - 1) % cols
        ox, oy = cc * cw, 66 + rr * ch
        im = Image.open(crop).convert('RGB')
        sc = min((cw - 30) / im.size[0], (ch - 200) / im.size[1])
        im = im.resize((int(im.size[0] * sc), int(im.size[1] * sc)))
        sheet.paste(im, (ox + 12, oy + 8))
        W0, H0 = im.size
        pm = meta[pi - 1] if pi - 1 < len(meta) else {}
        vp = vm.get(str(pm.get('id')) or str(pi)) or {}
        ps = {p['ref']: p for p in r['persons'] if p['panel'] == pi}
        for p in (vp.get('people') or []):
            bb = p.get('bbox')
            if not bb:
                continue
            x0, y0, x1, y1 = [float(v) for v in bb]
            bx0, by0 = ox + 12 + x0 / 1000 * W0, oy + 8 + y0 / 1000 * H0
            bx1, by1 = ox + 12 + x1 / 1000 * W0, oy + 8 + y1 / 1000 * H0
            mp = ps.get(p.get('ref'))
            unk = (not mp) or mp.get('final_name') == OTHER
            col = (145, 150, 160) if unk else (215, 45, 35)
            d.rectangle([bx0, by0, bx1, by1], outline=col, width=3)
            if mp:
                lbl = '%s = %s(%.2f)' % (str(p.get('ref'))[:10],
                                       mp['final_name'][:6], mp['final_sim'] or 0)
            else:
                lbl = '%s = ?' % str(p.get('ref'))[:10]
            d.rectangle([bx0, max(0, by0 - 24), bx0 + 9 * len(lbl) + 8, by0 + 4],
                        fill=col)
            d.text((bx0 + 5, max(0, by0 - 23)), lbl, font=f_tag, fill=(255, 255, 255))
        y = oy + 8 + H0 + 10
        for ln in [x for x in r['lines'] if x['panel'] == pi][:3]:
            who = ln.get('speaker_final') or ln.get('speaker_ref') or '?'
            d.text((ox + 14, y), '▸ %s：「%s」' % (who, (ln['text'] or '')[:28]),
                   font=f_s, fill='black')
            y += 21
        for mp in list(ps.values())[:3]:
            cd = '，'.join('%s %.2f' % (c[0], c[1]) for c in mp.get('final_cands', [])[:3])
            d.text((ox + 14, y), '   候选：%s ｜%s'
                   % (cd, (mp.get('final_why') or '')[:28]), font=f_s,
                   fill=(110, 120, 132))
            y += 21
    sp = os.path.join(OUT, '%s_v4.jpg' % r['tag'])
    sheet.save(sp, quality=92)
    sheets.append(sp)
    print('%s  %d KB' % (os.path.basename(sp), os.path.getsize(sp) // 1024))

z = os.path.join(OUT, 'P0五页接触印像_v4_框上带身份.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for p in sheets:
        f.write(p, os.path.basename(p))
print('zip %s %d KB' % (z, os.path.getsize(z) // 1024))

json.dump({'tau': TAU, 'delta': DELTA,
           'loo_table': [{'tau': t[0], 'delta': t[1], 'named': t[2], 'correct': t[3],
                          'precision': round(t[4], 3), 'recall': round(t[5], 3),
                          'f1': round(t[6], 3)} for t in table],
           'pilot5': {'total': stat['人物'], 'named': stat['已命名'],
                      'other_unknown': stat[OTHER], 'dist': dict(dist)}},
          io.open('data/tmp/d_layer_rule.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
json.dump(FIN, io.open(os.path.join(OUT, 'final.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('写出 data/tmp/d_layer_rule.json')
