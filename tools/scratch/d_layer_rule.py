# -*- coding: utf-8 -*-
"""D 层 v2：加"其他未知角色"类别 + 阈值来自留一扫描（τ=相似度下限, δ=与第二名的差距）。
同时重出印像：每个框**直接标注** ref→身份(置信度) 或 其他未知角色。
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
lab_idx = np.array([i for _, _, i in anchors])
lab_name = np.array([p for _, p, _ in anchors])
KNOWN = sorted(set(lab_name))
print('已命名锚点 %d ｜ 角色 %s' % (len(anchors), KNOWN))


def label_of_head(j, exclude_file=None):
    """给库内某张头图 j 解析身份：已命名→直连；未命名→传播（取它最近的已命名锚点，排除 exclude_file）"""
    nn = hf[j]
    if exclude_file and nn == exclude_file:
        return None, 0.0, ''
    if nn in ident:
        return ident[nn], None, '直连 ' + os.path.basename(nn)
    pos = [k for k, (ff, _, _) in enumerate(anchors) if exclude_file is None or ff != exclude_file]
    if not pos:
        return None, 0.0, ''
    pool = np.array([anchors[k][2] for k in pos])
    pnames = np.array([anchors[k][1] for k in pos])
    s2 = H[j] @ H[pool].T
    k = int(np.argmax(s2))
    return pnames[k], float(s2[k]), '传播 %s→%s' % (os.path.basename(nn),
                                                 os.path.basename(hf[pool[k]]))


def char_candidates(qvec, qfile=None, topk=6):
    """返回 [(角色, 分数, 证据)]：先全库近邻，每个近邻解析出身份（直连或传播），按角色取最高分。"""
    s = H @ qvec
    order = np.argsort(-s)
    best = {}
    for j in order[:topk]:
        if qfile and hf[j] == qfile:
            continue
        nm, sc2, why = label_of_head(int(j), exclude_file=qfile)
        if nm is None:
            continue
        cur = best.get(nm)
        cand = (float(sc2) if sc2 is not None else float(s[j]), why)
        if cur is None or cand[0] > cur[0]:
            best[nm] = cand
    out = sorted(((k, v[0], v[1]) for k, v in best.items()), key=lambda x: -x[1])
    return out


def decide(cands, tau, delta):
    if not cands:
        return '其他未知角色', 0.0, 0.0, []
    name, sc, why = cands[0]
    second = cands[1][1] if len(cands) > 1 else 0.0
    margin = sc - second
    if sc >= tau and margin >= delta:
        return name, sc, margin, cands
    return '其他未知角色', sc, margin, cands


# ---------- 留一扫描 τ/δ ----------
print('\n=== 留一扫描（在 229 条真值上）===')
rows = []
for f, p, i in anchors:
    # 排除自身：全库近邻里跳过自身文件；传播时也排除自身锚点
    s = H @ H[i]
    order = np.argsort(-s)
    best = {}
    for j in order[:6]:
        nn = hf[j]
        if nn == f:
            continue
        nm, sc2, why = label_of_head(int(j), exclude_file=f)
        if nm is None:
            continue
        cand = (float(sc2) if sc2 is not None else float(s[j]), why)
        cur = best.get(nm)
        if cur is None or cand[0] > cur[0]:
            best[nm] = cand
    cands = sorted(((k, v[0], v[1]) for k, v in best.items()), key=lambda x: -x[1])
    rows.append((p, cands))
bestrule = None
for tau in [x / 100 for x in range(60, 100, 2)]:
    for delta in [0.0, 0.01, 0.02, 0.03, 0.05, 0.08]:
        named = correct = 0
        for p, cands in rows:
            nm, sc, mg, _ = decide(cands, tau, delta)
            if nm != '其他未知角色':
                named += 1
                correct += (nm == p)
        if named == 0:
            continue
        prec = correct / named
        rec = correct / len(rows)
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
        if bestrule is None or (prec >= 0.95 and f1 > bestrule['f1']):
            bestrule = {'tau': tau, 'delta': delta, 'prec': prec, 'rec': rec,
                        'f1': f1, 'named': named}
print('  最佳规则（精度≥95%% 前提下 F1 最高）：τ=%.2f δ=%.2f → 精度 %.1f%% 召回 %.1f%% '
      'F1 %.3f（命名 %d/%d）' % (bestrule['tau'], bestrule['delta'],
      100 * bestrule['prec'], 100 * bestrule['rec'], bestrule['f1'],
      bestrule['named'], len(rows)))
TAU, DELTA = bestrule['tau'], bestrule['delta']

# ---------- 用新规则重跑 P0-5 的 79 个人物 ----------
proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
model = SiglipModel.from_pretrained('google/siglip-base-patch16-224')
model.eval()
FIN = json.load(io.open(os.path.join(OUT, 'final.json'), encoding='utf-8'))


def embed(imgs):
    inp = proc(images=imgs, return_tensors='pt')
    with torch.no_grad():
        v = model.get_image_features(**inp)
        if not torch.is_tensor(v):
            v = v.pooler_output
    v = v / v.norm(dim=-1, keepdim=True)
    return v.numpy().astype('float32')


imgs, metas = [], []
for r in FIN:
    for p in r['persons']:
        imgs.append(Image.open(p['head_path']).convert('RGB'))
        metas.append((r['tag'], p))
emb = embed(imgs)
stat = Counter()
dist = Counter()
for (tag, p), v in zip(metas, emb):
    cands = char_candidates(v)
    nm, sc, mg, cands = decide(cands, TAU, DELTA)
    p['final_name'] = nm
    p['final_sim'] = round(sc, 3)
    p['final_margin'] = round(mg, 3)
    p['final_cands'] = [(c[0], round(c[1], 3)) for c in cands[:3]]
    p['final_why'] = cands[0][2] if cands else ''
    stat['人物'] += 1
    if nm == '其他未知角色':
        stat['其他未知角色'] += 1
    else:
        stat['已命名'] += 1
        dist[nm] += 1
    for ln in r['lines']:
        if ln.get('speaker_ref') == p['ref'] and ln.get('panel') == p['panel']:
            ln['speaker_final'] = nm
print('\n=== P0-5 按新规则（τ=%.2f δ=%.2f）===' % (TAU, DELTA))
for k, v in stat.items():
    print('  %-14s %d' % (k, v))
print('  命名分布：%s' % dict(dist))
for r in FIN:
    ln_unk = sum(1 for x in r['lines'] if x.get('speaker_final') == '其他未知角色')
    print('  %s：人物 %d，台词 %d，其中说话人=其他未知 %d'
          % (r['tag'], len(r['persons']), len(r['lines']), ln_unk))

# ---------- 重出印像：框上直接标 ref→身份 ----------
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
    cols, cw, ch = 2, 700, 470
    rows = (len(crops) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cw, rows * ch + 62), 'white')
    d = ImageDraw.Draw(sheet)
    d.text((10, 10), '%s  p%04d  焦点=%s  格%d 人%d 台词%d   '
           % (r['tag'], r['page'], r['focus'], len(crops), len(r['persons']),
              len(r['lines'])), font=f_lab, fill='black')
    d.text((10, 38), '框边标签 = ref → 身份(相似度)；灰字 = 候选；下方台词 = 谁说的',
           font=f_s, fill=(110, 120, 132))
    for pi, crop in enumerate(crops, 1):
        rr, cc = (pi - 1) // cols, (pi - 1) % cols
        ox, oy = cc * cw, 62 + rr * ch
        im = Image.open(crop).convert('RGB')
        sc = min((cw - 30) / im.size[0], (ch - 170) / im.size[1])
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
            unk = (not mp) or mp.get('final_name') == '其他未知角色'
            col = (150, 155, 165) if unk else (215, 45, 35)
            d.rectangle([bx0, by0, bx1, by1], outline=col, width=3)
            lbl = '%s' % str(p.get('ref'))[:11]
            if mp:
                lbl += ' = %s(%.2f)' % (mp['final_name'], mp['final_sim'] or 0)
            d.rectangle([bx0, max(0, by0 - 22), bx0 + 12 + 7 * len(lbl), by0 + 3],
                        fill=col)
            d.text((bx0 + 5, max(0, by0 - 21)), lbl, font=f_tag,
                   fill=(255, 255, 255))
        y = oy + 8 + H0 + 8
        for ln in [x for x in r['lines'] if x['panel'] == pi][:3]:
            who = ln.get('speaker_final') or ln.get('speaker_ref') or '?'
            d.text((ox + 14, y), '▸ %s：「%s」' % (who, (ln['text'] or '')[:26]),
                   font=f_s, fill='black')
            y += 20
        for mp in list(ps.values())[:3]:
            cands = '，'.join('%s %.2f' % (c[0], c[1]) for c in mp.get('final_cands', [])[:3])
            d.text((ox + 14, y), '   候选：%s ｜证据 %s'
                   % (cands, (mp.get('final_why') or '')[:30]), font=f_s,
                   fill=(110, 120, 132))
            y += 20
    sp = os.path.join(OUT, '%s_v3.jpg' % r['tag'])
    sheet.save(sp, quality=92)
    sheets.append(sp)
    print('%s  %d KB' % (os.path.basename(sp), os.path.getsize(sp) // 1024))

z = os.path.join(OUT, 'P0五页接触印像_v3_框上带身份.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for p in sheets:
        f.write(p, os.path.basename(p))
print('zip %s %d KB' % (z, os.path.getsize(z) // 1024))

json.dump({'tau': TAU, 'delta': DELTA, 'rule': bestrule,
           'pilot5': {'total': stat['人物'], 'named': stat['已命名'],
                      'other_unknown': stat['其他未知角色'], 'dist': dict(dist)}},
          io.open('data/tmp/d_layer_rule.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
json.dump(FIN, io.open(os.path.join(OUT, 'final.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n写出 data/tmp/d_layer_rule.json')
