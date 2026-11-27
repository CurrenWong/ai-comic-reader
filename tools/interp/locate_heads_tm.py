# -*- coding: utf-8 -*-
"""① 用模板匹配把每个头图裁片贴回整页真实位置（写回 bbox_page，旧值存 bbox_page_prev）
   ② 同页头框两两算 IoU，≥0.5 判为重复：保留登记更早的那条，新条标 dup_of（不删文件、可回滚）
   只处理指定页；先备份 heads_v4.jsonl。
"""
import io
import json
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
PAGES = [int(x) for x in (sys.argv[1] if len(sys.argv) > 1 else '48,236,718,875,957').split(',')]
SRC = 'data/heads_v4.jsonl'
BAK = 'data/tmp/heads_v4.jsonl.bak_before_tm'
if not os.path.exists(BAK):
    shutil.copy2(SRC, BAK)
    print('备份 -> %s' % BAK)
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
rows = [json.loads(l) for l in io.open(SRC, encoding='utf-8') if l.strip()]
pages_im = {}


def locate(f, pg):
    if pg not in pages_im:
        pages_im[pg] = Image.open(idx[pg]['file']).convert('RGB')
    page = pages_im[pg]
    W0, H0 = page.size
    g0 = np.array(page.convert('L'))
    try:
        crop = Image.open(f).convert('RGB')
    except Exception:
        return None
    best = None
    for div in (3, 1):
        cw, ch = max(8, int(crop.size[0] / div)), max(8, int(crop.size[1] / div))
        if cw >= W0 or ch >= H0:
            continue
        g = np.array(crop.convert('L').resize((cw, ch), Image.LANCZOS))
        r = cv2.matchTemplate(g0, g, cv2.TM_CCOEFF_NORMED)
        _, mx, _, ml = cv2.minMaxLoc(r)
        if best is None or mx > best[0]:
            best = (mx, ml[0] / W0 * 1000, ml[1] / H0 * 1000, cw / W0 * 1000, ch / H0 * 1000, div)
    if best is None:
        return None
    return {'tm': round(float(best[0]), 3), 'bbox_page': [round(best[1], 1), round(best[2], 1),
                                                          round(best[3], 1), round(best[4], 1)],
            'div': best[5]}


n_loc = n_bad = 0
for r in rows:
    if r['page'] not in PAGES:
        continue
    for h in r.get('heads') or []:
        loc = locate(h['file'], r['page'])
        if not loc:
            n_bad += 1
            continue
        h['tm_score'] = loc['tm']
        if loc['tm'] >= 0.90:
            if h.get('bbox_page'):
                h['bbox_page_prev'] = h['bbox_page']
            h['bbox_page'] = loc['bbox_page']
            h['bbox_page_src'] = 'template_match@1/%d' % loc['div']
            n_loc += 1
        else:
            h['bbox_page_lowconf'] = loc['bbox_page']
            n_bad += 1
print('模板定位：成功 %d ｜ 低置信/失败 %d' % (n_loc, n_bad))

# ---- 去重（同页 IoU ≥ 0.5）----
def iou(a, b):
    ax0, ay0, ax1, ay1 = a[0], a[1], a[0] + a[2], a[1] + a[3]
    bx0, by0, bx1, by1 = b[0], b[1], b[0] + b[2], b[1] + b[3]
    ix = max(0, min(ax1, bx1) - max(ax0, bx0))
    iy = max(0, min(ay1, by1) - max(ay0, by0))
    inter = ix * iy
    u = a[2] * a[3] + b[2] * b[3] - inter
    return inter / u if u > 0 else 0


dups = []
for pg in PAGES:
    flat = []
    for r in rows:
        if r['page'] != pg:
            continue
        for k, h in enumerate(r.get('heads') or []):
            h.pop('dup_of', None)
            h.pop('dup_iou', None)
            if h.get('bbox_page'):
                flat.append((r['key'], k, h))
    for i in range(len(flat)):
        for j in range(i + 1, len(flat)):
            ka, ia, a = flat[i]
            kb, ib, b = flat[j]
            ov = iou(a['bbox_page'], b['bbox_page'])
            if ov < 0.5:
                continue
            # 登记更早的保留（key 字典序，其次记录内次序）
            lo, hi = ((ka, ia), a), ((kb, ib), b)
            keep, drop = (a, b) if lo[0] < hi[0] else (b, a)
            if drop.get('dup_of'):
                continue
            drop['dup_of'] = keep['file']
            drop['dup_iou'] = round(ov, 3)
            dups.append((pg, os.path.basename(drop['file']), os.path.basename(keep['file']),
                         round(ov, 3), drop.get('src'), keep.get('src')))
print('\n重复头 %d 条（跨记录全页比对）：' % len(dups))
for d in sorted(dups):
    print('  p%-4d %-16s ← 重复于 %-16s IoU %.2f  (被弃:%s / 保留:%s)' % d)

with io.open(SRC, 'w', encoding='utf-8') as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('\n已写回 %s' % SRC)
