# -*- coding: utf-8 -*-
"""解读流程（视觉解读流水线 v2）5 页测试：B 台词 → C 联合判定 → D 身份链接 → E 叙事 → F 校验 → G 产出

页 = 48 / 236 / 718 / 875 / 957（与 P0 试点同页，便于前后对比）
层与成本：
  B 台词层   本地几何，0 API
  C 联合判定 每页 1 次 VLM（说话人+人物 bbox+场景时间+动作+事件）
  D 身份链接 本地 SigLIP，0 API（锚点=真值表；规则=类锚点 top3 均值，τ=0.90，见 step06b）
  E 叙事层   1 次文本调用（5 页各一张剧情卡）
  F 校验层   本地对账（台词↔说话人↔bbox↔身份）
  G 产出层   接触印像 + md 报告（+ PNG）
"""
import io
import json
import os
import re
import sys
import time
import types
import importlib.machinery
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

OUT = 'data/tmp/interp5'
os.makedirs(OUT, exist_ok=True)
PAGES = [48, 236, 718, 875, 957]
TAU = 0.90
MODEL = 'google/siglip-base-patch16-224'
T0 = time.time()
USAGE = []

# ---------------- A 资产 ----------------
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
hf = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
H = np.load('data/tmp/emb_siglipbasepatch16224.npy').astype('float32')
hidx = {f: i for i, f in enumerate(hf)}
IDX = {c: np.array([hidx[f] for f in hf if ident.get(f) == c]) for c in CHARS}
print('A 资产：页 %d ｜ 真值表 %d 条 ｜ 头图嵌入 %d' % (len(PAGES), len(ident), len(hf)))

# ---------------- B 台词层（本地）----------------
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
        lines.append({'no': i, 'text': t, 'box': [x0, y0, x1, y1],
                      'cy': (y0 + y1) / 2, 'h': max(1.0, y1 - y0)})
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
        for l in inside:                      # 行距 < 1.2 倍行高 → 同一气泡
            if cur and l['cy'] - cur[-1]['cy'] > 1.2 * max(l['h'], cur[-1]['h']):
                bubbles.append(cur)
                cur = []
            cur.append(l)
        if cur:
            bubbles.append(cur)
        panels.append({'id': str(p.get('id')), 'bbox': [x, y, w, h],
                       'action': p.get('action'), 'shot': p.get('shot'),
                       'chars_prev': [c.get('appearance') for c in (p.get('chars') or [])],
                       'lines': inside,
                       'bubbles': [{'text': ' '.join(x2['text'] for x2 in b),
                                    'nos': [x2['no'] for x2 in b]} for b in bubbles]})
    B[pg] = {'file': idx[pg]['file'], 'chapter': idx[pg]['chapter'], 'panels': panels,
             'n_lines': len(lines), 'n_bubbles': sum(len(p['bubbles']) for p in panels)}
print('B 台词层：%s' % {pg: '%d 格/%d 气泡/%d 行' % (len(B[pg]['panels']), B[pg]['n_bubbles'],
                                                B[pg]['n_lines']) for pg in PAGES})

# ---------------- C 联合判定（每页 1 次）----------------
C_PROMPT = """图1 是一页漫画（阅读顺序：右→左，上→下）。下面列出本页 OCR 抓到的文字行
（行号 : 文本，并给出它所在的格号）：

{ocr_block}

请输出 JSON（**只输出 JSON**）：
{{"place":"地点（如 老君山·庭院）","time":"时间（如 夜 / 清晨 / 不明）",
 "people":[{{"ref":"p1","panel":"格号","bbox":[左,上,右,下],
            "action":"此刻动作","emotion":"表情"}}],
 "lines":[{{"no":行号,"speaker":"p1","confidence":0.9}}],
 "events":[{{"subject":"p1","action":"做了什么","object":"p2 或 空"}}]}}

规则：
1. bbox 用 **0-1000 相对整页** 归一化、[左,上,右,下]；每个可见人物都要回标（远景小人也标）。
2. lines 只能引用上面出现的行号，**不要编台词**；若该句在画面里找不到说话人（旁白/画外音）
   填 "NARRATION"；置信度低于 0.5 的宁可填 NARRATION。
3. people 里同一页同一个人只出现一次，ref 用 p1,p2,…；不确定性别/年龄时可省略。
4. events 只写画面能支撑的事件，没有就给空数组。"""


def ask_page(pg):
    b = B[pg]
    blk = '\n'.join('[格%s] %d : %s' % (p['id'], l['no'], l['text'])
                    for p in b['panels'] for l in p['lines'])
    if not blk.strip():
        return {'place': None, 'time': None, 'people': [], 'lines': [], 'events': [],
                '_note': 'no_text'}
    txt, u = vlm.ask_img(b['file'], C_PROMPT.format(ocr_block=blk), max_tokens=2200,
                         temperature=0.02, json_only=True)
    USAGE.append(u)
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
CACHE = os.path.join(OUT, 'c_layer.json')
if os.path.exists(CACHE) and '--fresh' not in sys.argv:
    C = {int(k): v for k, v in json.load(io.open(CACHE, encoding='utf-8')).items()}
    print('  C 层复用缓存 %s（%d 页，0 次调用）' % (CACHE, len(C)), flush=True)
else:
    for pg in PAGES:
        C[pg] = ask_page(pg)
        print('  C 层 p%-4d：人 %d ｜ 台词归属 %d ｜ %s / %s'
              % (pg, len(C[pg].get('people') or []), len(C[pg].get('lines') or []),
                 C[pg].get('place'), C[pg].get('time')), flush=True)
    json.dump(C, io.open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------------- D 身份链接（本地 SigLIP）----------------
from transformers import AutoProcessor, SiglipModel
proc = AutoProcessor.from_pretrained(MODEL)
sig = SiglipModel.from_pretrained(MODEL)
sig.eval()


def embed_imgs(imgs):
    out = []
    for i in range(0, len(imgs), 16):
        inp = proc(images=imgs[i:i + 16], return_tensors='pt')
        with torch.no_grad():
            v = sig.get_image_features(**inp)
            if not torch.is_tensor(v):
                v = v.pooler_output
        out.append((v / v.norm(dim=-1, keepdim=True)).numpy().astype('float32'))
    return np.vstack(out) if out else np.zeros((0, 768), 'float32')


def top3(i, c):
    V = H[IDX[c]] @ H[i]
    return float(np.sort(V)[-3:].mean()) if len(V) else -1.0


crops, meta = [], []
for pg in PAGES:
    im = Image.open(B[pg]['file']).convert('RGB')
    W, Hp = im.size
    for p in C[pg].get('people') or []:
        bb = p.get('bbox') or []
        if len(bb) != 4:
            continue
        x0, y0, x1, y1 = [float(v) for v in bb]
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        if x1 - x0 < 8 or y1 - y0 < 8:
            meta.append({'page': pg, 'ref': p.get('ref'), 'bbox': bb, 'char': None,
                         'score': None, 'note': 'bbox 无效'})
            continue
        c = im.crop((int(x0 / 1000 * W), int(y0 / 1000 * Hp),
                     int(x1 / 1000 * W), int(y1 / 1000 * Hp)))
        crops.append(c)
        meta.append({'page': pg, 'ref': p.get('ref'), 'bbox': [x0, y0, x1, y1],
                     'panel': p.get('panel'), 'action': p.get('action'),
                     'emotion': p.get('emotion'), 'char': None, 'score': None})
Q = embed_imgs(crops)
qi = 0
for m in meta:
    if m.get('note'):
        continue
    v = Q[qi]
    qi += 1
    # 查询图不在锚点集里 → 直接与各角色锚点算 top3 余弦均值
    sc = {}
    for c in CHARS:
        V = H[IDX[c]] @ v
        sc[c] = float(np.sort(V)[-3:].mean()) if len(V) else -1.0
    b = max(sc, key=sc.get)
    m['best'] = b
    m['score'] = round(sc[b], 4)
    if sc[b] >= TAU:
        m['char'] = b
json.dump(meta, io.open(os.path.join(OUT, 'd_layer.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
linked = [m for m in meta if m.get('char')]
print('D 身份链接：%d 人 → 链接上 %d（%.0f%%）' % (len(meta), len(linked),
                                            100 * len(linked) / max(1, len(meta))))

# 与「该页 YOLO 头图（权威记录）里已命名的头」对照
heads_by_page = defaultdict(list)
for line in io.open('data/heads_v4.jsonl', encoding='utf-8'):
    r = json.loads(line)
    if r['page'] not in PAGES:
        continue
    for h in r['heads']:
        heads_by_page[r['page']].append({'file': h['file'], 'desc': h.get('desc'),
                                         'truth': ident.get(h['file'])})
json.dump({str(k): v for k, v in heads_by_page.items()},
          io.open(os.path.join(OUT, 'page_heads_truth.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---------------- D2：用该页 YOLO 头框（权威切头）认身份 ----------------
# 头框与锚点同域（都是切出来的头图），命中即用；这是 D 层该走的主路
pan_pages = {}
for l in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(l)
    if r['page'] in PAGES:
        pan_pages[r['page']] = r
head_pg = defaultdict(list)
# 头部身份来源：① 真值表（权威标注）② step06b 判定（标定过的规则）
HID = {}
if os.path.exists('data/tmp/heads_v4_identity.jsonl'):
    for l in io.open('data/tmp/heads_v4_identity.jsonl', encoding='utf-8'):
        r0 = json.loads(l)
        if r0.get('decision') == 'known' and r0.get('char'):
            HID[r0['file']] = (r0['char'], r0.get('score'), 'step06b')
for line in io.open('data/heads_v4.jsonl', encoding='utf-8'):
    r = json.loads(line)
    if r['page'] not in PAGES:
        continue
    pbox = None
    for p in (pan_pages.get(r['page'], {}).get('panels') or []):
        if str(p.get('id')) == str(r['panel']) and p.get('bbox'):
            pbox = [float(v) for v in p['bbox']]
    pw = ph = None
    if pbox:
        im0 = Image.open(idx[r['page']]['file'])
        W0, H0 = im0.size
        pw, ph = pbox[2] / 1000 * W0 * 3, pbox[3] / 1000 * H0 * 3   # 格图（×3）像素尺寸
    for h in r['heads']:
        bp = h.get('bbox_page')                  # 整页补切的头：页面归一化 [x,y,w,h]
        if bp and not pbox:
            gx0, gy0 = float(bp[0]), float(bp[1])
            gx1, gy1 = gx0 + float(bp[2]), gy0 + float(bp[3])
        elif pbox and (h.get('bbox_in_panel') or h.get('bbox_px') or h.get('bbox')):
            bb = h.get('bbox_in_panel')
            if bb:                               # 新版 step06：已是格内 0-1000
                nx0, ny0, nx1, ny1 = [float(v) for v in bb]
            else:                                # 旧版记录：×3 格图像素
                bb = h.get('bbox_px') or h.get('bbox')
                nx0, ny0, nx1, ny1 = (float(bb[0]) / pw * 1000, float(bb[1]) / ph * 1000,
                                      float(bb[2]) / pw * 1000, float(bb[3]) / ph * 1000)
            gx0 = pbox[0] + nx0 / 1000 * pbox[2]
            gy0 = pbox[1] + ny0 / 1000 * pbox[3]
            gx1 = pbox[0] + nx1 / 1000 * pbox[2]
            gy1 = pbox[1] + ny1 / 1000 * pbox[3]
        else:
            continue
        ch = ident.get(h['file'])
        src = 'truth' if ch else None
        sc0 = None
        if not ch and h['file'] in HID:
            ch, sc0, src = HID[h['file']]
        head_pg[r['page']].append({'file': h['file'], 'desc': h.get('desc'),
                                   'truth': ch, 'src': src, 'hid_score': sc0,
                                   'cx': (gx0 + gx1) / 2, 'cy': (gy0 + gy1) / 2,
                                   'score': h.get('score'), 'panel': r['panel']})
print('   该 5 页权威头框 %d 个，其中带身份 %d（truth %d / step06b %d）'
      % (sum(len(v) for v in head_pg.values()),
         sum(1 for v in head_pg.values() for h in v if h['truth']),
         sum(1 for v in head_pg.values() for h in v if h['src'] == 'truth'),
         sum(1 for v in head_pg.values() for h in v if h['src'] == 'step06b')))
D2 = []
for m in meta:
    if not m.get('bbox'):
        continue
    cx = (m['bbox'][0] + m['bbox'][2]) / 2
    cy = (m['bbox'][1] + m['bbox'][3]) / 2
    best, bd = None, 9e9
    for h in head_pg.get(m['page'], []):
        d = ((h['cx'] - cx) ** 2 + (h['cy'] - cy) ** 2) ** 0.5
        if d < bd:
            best, bd = h, d
    if best and bd <= 90:                       # 90/1000 页宽内的最近头
        m['head_match'] = best['file']
        m['head_dist'] = round(bd, 1)
        m['head_truth'] = best['truth']
        m['head_desc'] = best['desc']
        D2.append(m)
known_by_head = [m for m in D2 if m.get('head_truth')]
print('D2 头框匹配：%d 人匹配到该页权威头框，其中 %d 个带真值身份'
      % (len(D2), len(known_by_head)))
mism = [m for m in known_by_head if m.get('char') and m['char'] != m['head_truth']]
print('   两路冲突（C框裁图 vs 权威头框）：%d 条' % len(mism))
json.dump(meta, io.open(os.path.join(OUT, 'd_layer.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# ---------------- E 叙事层（1 次文本调用）----------------
def compact(pg):
    c = C[pg]
    return {'page': pg, 'chapter': B[pg]['chapter'], 'place': c.get('place'),
            'time': c.get('time'),
            'people': [{'ref': p['ref'], 'panel': p.get('panel'),
                        'action': p.get('action'), 'emotion': p.get('emotion')}
                       for p in (c.get('people') or [])[:12]],
            'lines': [{'text': next((l['text'] for pa in B[pg]['panels'] for l in pa['lines']
                                     if l['no'] == x.get('no')), ''),
                       'speaker': x.get('speaker')} for x in (c.get('lines') or [])[:20]],
            'events': c.get('events') or []}


E_PROMPT = """下面是漫画 5 页的机器结构化结果（JSON 数组）。每页来自不同的章，**不要编造跨页情节**。

{data}

请为**每一页**写一张剧情卡，输出 JSON（四个字段**一个都不能少**）：
{{"cards":[{{"page":48,"场景":"地点·时间","要旨":"一到两句话（谁做了什么、结果如何），不超过 60 字",
           "在场":"角色名或人物记号（如 p1、p2；可用中文名就写中文名）","关键词":["…","…"]}}]}}

要求：只依据上面的结构化结果，不要添加未出现的信息；**"要旨"必须填写**，不能省略、不能为空；
每一页都要有一张卡；只输出 JSON。"""
edata = json.dumps([compact(pg) for pg in PAGES], ensure_ascii=False, indent=1)
EC = os.path.join(OUT, 'e_layer.json')
if os.path.exists(EC):
    E = json.load(io.open(EC, encoding='utf-8'))
    print('E 叙事层：复用缓存（%d 张剧情卡，0 次调用）' % len(E.get('cards') or []))
else:
    etxt, eu = vlm.ask_text(E_PROMPT.format(data=edata), max_tokens=1600, temperature=0.3,
                            json_only=True)
    USAGE.append(eu)
    m = re.search(r'\{.*\}', etxt, re.S)
    try:
        E = json.loads(m.group(0)) if m else {}
    except Exception:
        E = {}
    json.dump(E, io.open(EC, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('E 叙事层：%d 张剧情卡' % len(E.get('cards') or []))
bad_cards = [c.get('page') for c in (E.get('cards') or [])
             if not c.get('要旨') or not c.get('场景')]
miss_pages = [pg for pg in PAGES if pg not in {c.get('page') for c in (E.get('cards') or [])}]
print('E 字段完整性：缺字段的页 %s ｜ 缺卡的页 %s' % (bad_cards or '无', miss_pages or '无'))

# ---------------- F 校验层（本地对账）----------------
conf = []
for pg in PAGES:
    c = C[pg]
    refs = {p.get('ref') for p in (c.get('people') or [])}
    nob = [p.get('ref') for p in (c.get('people') or []) if not p.get('bbox')]
    for x in (c.get('lines') or []):
        sp = x.get('speaker')
        if sp and sp not in refs and sp != 'NARRATION':
            conf.append({'page': pg, 'type': '说话人不在人物表', 'detail': '%s ← 行%s'
                         % (sp, x.get('no'))})
    for r in nob:
        conf.append({'page': pg, 'type': '人物缺 bbox', 'detail': r})
    lines = {l['no'] for p in B[pg]['panels'] for l in p['lines']}
    for x in (c.get('lines') or []):
        if x.get('no') not in lines:
            conf.append({'page': pg, 'type': '台词行号越界', 'detail': str(x.get('no'))})
json.dump(conf, io.open(os.path.join(OUT, 'conflicts.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('F 校验层：冲突 %d 条' % len(conf))

# ---------------- 指标 ----------------
n_people = len(meta)
n_bbox = sum(1 for pg in PAGES for p in (C[pg].get('people') or []) if p.get('bbox'))
n_lines_c = sum(len(C[pg].get('lines') or []) for pg in PAGES)
n_attr = sum(1 for pg in PAGES for x in (C[pg].get('lines') or []) if x.get('speaker'))
n_lines_b = sum(B[pg]['n_lines'] for pg in PAGES)
stat = {'pages': PAGES, 'calls': len(USAGE),
        'seconds': round(time.time() - T0, 1),
        'B_lines': n_lines_b,
        'B_bubbles': sum(B[pg]['n_bubbles'] for pg in PAGES),
        'C_people': n_people, 'C_people_with_bbox': n_bbox,
        'bbox_rate': round(100 * n_bbox / max(1, n_people), 1),
        'C_lines_attributed': n_attr, 'C_lines': n_lines_c,
        'attr_rate': round(100 * n_attr / max(1, n_lines_c), 1),
        'D1_linked': len(linked), 'D1_rate': round(100 * len(linked) / max(1, n_people), 1),
        'D2_matched': len(D2), 'D2_rate': round(100 * len(D2) / max(1, n_people), 1),
        'D2_with_identity': len(known_by_head),
        'D2_rate_identity': round(100 * len(known_by_head) / max(1, n_people), 1),
        'page_heads': sum(len(v) for v in head_pg.values()),
        'page_heads_with_identity': sum(1 for v in head_pg.values() for h in v if h['truth']),
        'F_conflicts': len(conf)}
json.dump(stat, io.open(os.path.join(OUT, 'stat.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n指标：%s' % stat)
print('总耗时 %.0f 秒 ｜ VLM 调用 %d 次' % (stat['seconds'], stat['calls']))
