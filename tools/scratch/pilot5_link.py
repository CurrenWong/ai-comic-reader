# -*- coding: utf-8 -*-
"""P0-5 收尾：D 层身份链接（本地 SigLIP）+ 说话人落地 + 抽检接触印像 + 指标。
"""
import io
import json
import os
from collections import Counter

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/pilot5'
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
RES = json.load(io.open(os.path.join(OUT, 'vlm_results.json'), encoding='utf-8'))

# 锚点与全库头图
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy')
hidx = {f: i for i, f in enumerate(hf)}
ident = {}
for p, v in T['person'].items():
    for e in v['entries']:
        ident[e['file']] = p

import sys
import types
import importlib.machinery
# torchaudio 原生库在本机加载失败（WinError 127），会连带 transformers 导入报错；
# 这里注入一个最小替身，只为让 transformers 的可用性探测通过（本流程不碰音频）。
if 'torchaudio' not in sys.modules:
    try:
        import torchaudio  # noqa
    except Exception:
        _m = types.ModuleType('torchaudio')
        _m.__spec__ = importlib.machinery.ModuleSpec('torchaudio', None)
        _m.__version__ = '2.6.0'
        sys.modules['torchaudio'] = _m

from transformers import AutoProcessor, SiglipModel

MODEL = 'google/siglip-base-patch16-224'
proc = AutoProcessor.from_pretrained(MODEL)
model = SiglipModel.from_pretrained(MODEL)
model.eval()


def embed(imgs):
    inp = proc(images=imgs, return_tensors='pt')
    with torch.no_grad():
        v = model.get_image_features(**inp)
        if not torch.is_tensor(v):
            v = v.pooler_output
    v = v / v.norm(dim=-1, keepdim=True)
    return v.numpy().astype('float32')


def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_lab, f_small = font(19, True), font(15)
stats = Counter()
per_page = []
sheets = []

for r in RES:
    crops = r['crops']
    meta = r['panels_meta']
    vm_panels = {str(p.get('panel')): p for p in (r['vlm'].get('panels') or [])}
    # 1) 收集所有人物框 → 裁头部 → 批量嵌入
    crops_for_emb, meta_person = [], []
    for pi, crop in enumerate(crops, 1):
        pm = meta[pi - 1] if pi - 1 < len(meta) else {}
        vp = vm_panels.get(str(pm.get('id')) or str(pi)) or {}
        for p in (vp.get('people') or []):
            bb = p.get('bbox')
            if not bb or len(bb) != 4:
                stats['人物_无bbox'] += 1
                continue
            x0, y0, x1, y1 = [float(v) for v in bb]
            im = Image.open(crop).convert('RGB')
            W, Hh = im.size
            bx0, by0 = max(0, x0 / 1000 * W), max(0, y0 / 1000 * Hh)
            bx1, by1 = min(W, x1 / 1000 * W), min(Hh, y1 / 1000 * Hh)
            if bx1 - bx0 < 8 or by1 - by0 < 8:
                stats['人物_框退化'] += 1
                continue
            head = im.crop((bx0, by0, bx1, min(by1, by0 + (by1 - by0) * 0.55)))
            hp = os.path.join(OUT, 'head_%s_p%d_%s.jpg'
                              % (r['tag'], pi, str(p.get('ref'))[:12].replace('/', '_')))
            head.save(hp, quality=92)
            crops_for_emb.append(head)
            meta_person.append({'panel': pi, 'ref': p.get('ref'), 'box': bb,
                                'head_path': hp, 'action': p.get('action'),
                                'emotion': p.get('emotion'), 'crop': crop})
            stats['人物_有bbox'] += 1
    emb = embed(crops_for_emb) if crops_for_emb else np.zeros((0, 768), 'float32')
    if len(emb):
        sims = emb @ H.T
        for k, mp in enumerate(meta_person):
            order = np.argsort(-sims[k])
            top = [(hf[j], float(sims[k][j])) for j in order[:5]]
            named = [(f, s) for f, s in top if f in ident]
            mp['nn_all'] = [(f, round(s, 3), ident.get(f)) for f, s in top[:3]]
            mp['identity'] = named[0][1] if named and named[0][1] >= 0.86 else None
            mp['identity_sim'] = round(named[0][1], 3) if named else None
            mp['identity_candidates'] = [(ident.get(f), round(s, 3)) for f, s in top
                                          if f in ident][:3]
            if mp['identity']:
                stats['身份_已链接'] += 1
            else:
                stats['身份_未定'] += 1
    # 2) 台词 → 说话人
    lines_out = []
    for pi, pm in enumerate(meta, 1):
        vp = vm_panels.get(str(pm.get('id')) or str(pi)) or {}
        ref2p = {p.get('ref'): p for p in (vp.get('people') or [])}
        for ln in (vp.get('lines') or []):
            sp = ln.get('speaker_ref')
            mp = next((m for m in meta_person
                       if m['panel'] == pi and m['ref'] == sp), None)
            lines_out.append({'panel': pi, 'text': ln.get('text'),
                              'speaker_ref': sp,
                              'identity': mp['identity'] if mp else None,
                              'sim': mp.get('identity_sim') if mp else None,
                              'conf': ln.get('confidence')})
            stats['台词总数'] += 1
            if sp == 'NARRATION':
                stats['台词_旁白'] += 1
            elif mp:
                stats['台词_有人物对应'] += 1
                if mp['identity']:
                    stats['台词_说话人有身份'] += 1
            else:
                stats['台词_无对应人物'] += 1
    r['persons'] = meta_person
    r['lines'] = lines_out
    per_page.append(r)
    # 3) 接触印像
    cols = 3
    cw = 460
    rows = (len(crops) + cols - 1) // cols
    ch = 330
    sheet = Image.new('RGB', (cols * cw, rows * ch + 46), 'white')
    d = ImageDraw.Draw(sheet)
    d.text((10, 12), '%s  p%04d  焦点=%s  格%d 人%d 台词%d'
           % (r['tag'], r['page'], r['focus'], len(crops), len(meta_person),
              len(lines_out)), font=f_lab, fill='black')
    for pi, crop in enumerate(crops, 1):
        rr, cc = (pi - 1) // cols, (pi - 1) % cols
        ox, oy = cc * cw, 46 + rr * ch
        im = Image.open(crop).convert('RGB')
        sc = min((cw - 20) / im.size[0], (ch - 130) / im.size[1])
        im = im.resize((int(im.size[0] * sc), int(im.size[1] * sc)))
        sheet.paste(im, (ox + 10, oy + 8))
        pm = meta[pi - 1] if pi - 1 < len(meta) else {}
        vp = vm_panels.get(str(pm.get('id')) or str(pi)) or {}
        W0, H0 = im.size
        for p in (vp.get('people') or []):
            bb = p.get('bbox')
            if not bb:
                continue
            x0, y0, x1, y1 = [float(v) for v in bb]
            d.rectangle([ox + 10 + x0 / 1000 * W0, oy + 8 + y0 / 1000 * H0,
                         ox + 10 + x1 / 1000 * W0, oy + 8 + y1 / 1000 * H0],
                        outline=(220, 40, 30), width=2)
        mp = [m for m in meta_person if m['panel'] == pi]
        txt = []
        for ln in [x for x in lines_out if x['panel'] == pi][:3]:
            who = ln['identity'] or ln['speaker_ref'] or '?'
            txt.append('%s：「%s」' % (who, (ln['text'] or '')[:14]))
        idtxt = '  '.join('%s=%s(%.2f)' % (m['ref'], m['identity'] or '?',
                                           m.get('identity_sim') or 0)
                          for m in mp[:3])
        d.text((ox + 12, oy + 8 + H0 + 6), (idtxt or '（无人')[:52], font=f_small,
          fill=(150, 40, 30))
        for k, t in enumerate(txt[:2]):
            d.text((ox + 12, oy + 8 + H0 + 26 + k * 19), t[:40], font=f_small,
                   fill='black')
    sp = os.path.join(OUT, '%s.jpg' % r['tag'])
    sheet.save(sp, quality=90)
    sheets.append(sp)

json.dump(per_page, io.open(os.path.join(OUT, 'final.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('=== P0-5 指标 ===')
for k, v in stats.items():
    print('  %-16s %d' % (k, v))
print('\n=== 每页明细 ===')
for r in per_page:
    ids = Counter(p['identity'] for p in r['persons'] if p['identity'])
    print('\n【%s】p%04d 焦点=%s' % (r['tag'], r['page'], r['focus']))
    print('  人物 %d：%s' % (len(r['persons']), dict(ids) or '无身份'))
    print('  人物最近邻：')
    for p in r['persons'][:6]:
        print('    格%d %-12s → %s' % (p['panel'], str(p['ref'])[:12], p['nn_all']))
    print('  台词 %d 条：' % len(r['lines']))
    for ln in r['lines'][:6]:
        print('    格%d %-12s 「%s」' % (ln['panel'], str(ln['speaker_ref'])[:12],
                                       (ln['text'] or '')[:22]))
print('\n印像：%s' % ', '.join(os.path.basename(s) for s in sheets))
