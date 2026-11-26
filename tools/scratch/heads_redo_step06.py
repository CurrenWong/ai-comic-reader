# -*- coding: utf-8 -*-
"""把切头做对：完全照 step06_heads.py 的做法重跑 5 页 26 格
   ① 格来源 = data/panels.jsonl（与 heads_v4 同源，框位才对得上）
   ② 送进模型的是 ×3 放大的格图（不是原尺寸）
   ③ step06 原样 prompt + json_repair 兜底
   ④ kind 过滤（ratio>1.35 或 area>0.40 → 非头）+ OCR 文字重叠否决
   ⑤ 身份判定 = 同域验证过的 R2 规则（92% 对、0% 进簇、0 串角色），只有 R2 否掉的才归簇
"""
import concurrent.futures as cf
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
from PIL import Image, ImageDraw, ImageFont
import vlm
from transformers import AutoProcessor, SiglipModel

PAGES = {236, 48, 718, 875, 957}
OUTDIR = 'chars/temp/pilot5_heads'
os.makedirs(OUTDIR, exist_ok=True)
TMP = 'data/tmp/pilot5_pc'
os.makedirs(TMP, exist_ok=True)

# step06 原样 prompt
PROMPT = """这是一格漫画。请给出画面中**每个可见人物的头部**外接框（含头发，**不含肩膀和身体**）。

坐标用 0-1000 归一化，相对这张图：[左, 上, 宽, 高]。

输出 JSON：
{"heads":[{"bbox":[x,y,w,h],"desc":"发型+发色+瞳色+显著配饰，用于辨认","conf":0.0}]}

规则：
1. 只框头部：下边界到下巴/颈部为止，**不要包含肩膀、胸部和手臂**。
2. 头部是竖长的：**宽应小于高**（宽 ≤ 高度的 1.2 倍）。框得太宽说明框进了身体。
3. 远景里的小人物、群像里的每个头都要框，不要因为小就跳过。
4. 不要框台词气泡、不要框整格。
5. 侧脸、背影也照框。
6. 只输出 JSON。"""

rows = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8') if l.strip()]
sel = [r for r in rows if r.get('page') in PAGES]
jobs = [(r, pn) for r in sel for pn in (r.get('panels') or []) if pn.get('bbox')]
print('试点页 %d 页，待切格 %d 个' % (len(sel), len(jobs)))


def ask(img_path):
    txt, u = vlm.ask_img(img_path, PROMPT, max_tokens=900, temperature=0.02,
                         json_only=True)
    m = re.search(r'\{.*\}', txt, re.S)
    if not m:
        return {'heads': []}
    try:
        return json.loads(m.group(0))
    except Exception:
        try:
            from json_repair import repair_json
            v = repair_json(m.group(0), return_objects=True)
            return v if isinstance(v, dict) else {'heads': []}
        except Exception:
            return {'heads': []}


def work(job):
    r, pn = job
    im = Image.open(r['file']).convert('RGB')
    W, H = im.size
    x, y, w, h = pn['bbox']
    box = (int(x / 1000 * W), int(y / 1000 * H), int((x + w) / 1000 * W),
           int((y + h) / 1000 * H))
    if box[2] - box[0] < 40 or box[3] - box[1] < 40:
        return None
    crop = im.crop(box)
    big = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
    key = '%d_%s' % (r['page'], pn.get('id'))
    tmp = os.path.join(TMP, 'pc_%s.jpg' % key)
    big.save(tmp, quality=94)
    data = ask(tmp)
    heads = data.get('heads') or []
    rec = {'key': key, 'page': r['page'], 'panel': pn.get('id'), 'panel_bbox': pn['bbox'],
           'src': r['file'], 'crop': os.path.relpath(tmp, os.getcwd()).replace('\\', '/'),
           'heads': []}
    bw_, bh_ = big.size
    for i, hd in enumerate(heads, 1):
        bb = hd.get('bbox') or []
        if len(bb) != 4 or bb[2] < 20 or bb[3] < 20:
            continue
        if max(bb) <= 1000.5:
            x0, y0 = bb[0] / 1000 * bw_, bb[1] / 1000 * bh_
            x1, y1 = bb[2] / 1000 * bw_, bb[3] / 1000 * bh_
        else:
            x0, y0, x1, y1 = bb[0], bb[1], bb[2], bb[3]
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(bw_, x1), min(bh_, y1)
        if x1 - x0 < 8 or y1 - y0 < 8:
            continue
        hc = big.crop((int(x0), int(y0), int(x1), int(y1)))
        hw, hh2 = hc.size
        ratio = max(hw, hh2) / max(1.0, min(hw, hh2))
        area = (hw * hh2) / float(bw_ * bh_)
        kind = 'head' if (ratio <= 1.35 and area <= 0.40) else 'body'
        fn = 'p%04d_%s_%d.jpg' % (r['page'], pn.get('id'), i)
        fp = os.path.join(OUTDIR, fn)
        hc.save(fp, quality=93)
        # bbox 换算回"格内归一化"，便于在格图上画框
        rec['heads'].append({
            'i': i, 'bbox_in_panel': [round(x0 / bw_ * 1000, 1), round(y0 / bh_ * 1000, 1),
                                      round(x1 / bw_ * 1000, 1), round(y1 / bh_ * 1000, 1)],
            'desc': hd.get('desc'), 'conf': hd.get('conf'), 'kind': kind,
            'ratio': round(ratio, 2), 'area': round(area, 3),
            'file': os.path.relpath(fp, os.getcwd()).replace('\\', '/'),
            'size': list(hc.size)})
    return rec


recs = {}
with cf.ThreadPoolExecutor(4) as ex:
    futs = {ex.submit(work, j): j for j in jobs}
    for k, f in enumerate(cf.as_completed(futs), 1):
        try:
            rec = f.result()
        except Exception as e:
            print('  ! 失败 %s' % str(e)[:70], flush=True)
            continue
        if not rec:
            continue
        recs[rec['key']] = rec
        print('  [%d/%d] p%s 格%s → %d 个头' % (k, len(jobs), rec['page'], rec['panel'],
                                               len(rec['heads'])), flush=True)
json.dump(list(recs.values()), io.open('data/tmp/pilot5_heads_step06.json', 'w',
                                       encoding='utf-8'), ensure_ascii=False, indent=1)

allh = [h for rc in recs.values() for h in rc['heads']]
print('\n检出 %d 个头框（其中 kind=body 的非头候选 %d 个）'
      % (len(allh), sum(1 for h in allh if h['kind'] == 'body')))

# OCR 文字重叠否决（页归一化换算：格 bbox + 格内 bbox）
def xyxy(b):
    a, b2, c, d = [float(v) for v in b]
    if c > a and d > b2 and a < 500:
        return a, b2, c, d
    return a, b2, a + c, b2 + d


ocr = defaultdict(list)
for line in io.open('data/ocr.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for ln in r.get('lines', []):
        nb = ln.get('norm') or ln.get('box')
        if nb:
            ocr[r.get('page')].append(xyxy(nb))
for rc in recs.values():
    px, py, pw, ph = rc['panel_bbox']
    for h in rc['heads']:
        bx0, by0, bx1, by1 = h['bbox_in_panel']
        gx0, gy0 = px + bx0 / 1000 * pw, py + by0 / 1000 * ph
        gx1, gy1 = px + bx1 / 1000 * pw, py + by1 / 1000 * ph
        cx, cy = (gx0 + gx1) / 2, (gy0 + gy1) / 2
        hit = any(a <= cx <= c and b2 <= cy <= d
                  for (a, b2, c, d) in ocr.get(rc['page'], []))
        h['is_text'] = bool(hit)
print('文字重叠命中：%d' % sum(1 for h in allh if h.get('is_text')))
KEEP = [h for h in allh if h['kind'] == 'head' and not h.get('is_text')]
print('保留 %d 个（剔 body %d + 文字 %d）'
      % (len(KEEP), sum(1 for h in allh if h['kind'] == 'body'),
         sum(1 for h in allh if h.get('is_text'))))

# ---------- 身份：R2（同域验证过的规则）----------
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
CL = np.load('data/tmp/pilot5/unk_clusters.npy')
CHARS = sorted(set(ident.values()))
ana = [(f, ident[f], hidx[f]) for f in hf if f in ident]
lab_idx = np.array([i for _, _, i in ana])
lab_name = np.array([n for _, n, _ in ana])
mus, pool = {}, []
for c in CHARS:
    pos = np.where(lab_name == c)[0]
    vs = []
    for k in pos:
        others = lab_idx[pos[pos != k]]
        if len(others) >= 3:
            s = H[lab_idx[k]] @ H[others].T
            vs.append(float(np.sort(s)[-3:].mean()))
    mus[c] = float(np.mean(vs))
    pool += vs
SIG = float(np.std(pool))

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


Q = embed([h['file'] for h in KEEP])
for h, q in zip(KEEP, Q):
    s = H[lab_idx] @ q
    z = {c: (float(np.sort(s[lab_name == c])[-3:].mean()) - mus[c]) / SIG for c in CHARS}
    best = max(z, key=z.get)
    h['z_known'] = round(z[best], 2)
    if z[best] >= 0.30:
        h['final'], h['why'] = best, '已知 z=%.2f' % z[best]
    else:
        h['final'] = '未知簇%d' % int((CL @ q).argmax())
        h['why'] = '新角色（已知侧最高 %.2f）' % z[best]
cnt = Counter(h['final'] for h in KEEP)
print('\n=== 结果（step06 同口径切头 + R2 判定）===')
print('  已知：%s' % {c: cnt.get(c, 0) for c in CHARS})
cl = sorted([g for g in cnt if g.startswith('未知簇')], key=lambda g: -cnt[g])
print('  未知簇 %d 个：%s' % (len(cl), {g: cnt[g] for g in cl[:8]}))
json.dump([{k: v for k, v in h.items() if k != 'size'} for h in KEEP],
          io.open('data/tmp/pilot5_heads_kept.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
