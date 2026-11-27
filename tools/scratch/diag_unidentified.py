# -*- coding: utf-8 -*-
"""诊断口径 A 下 38 个「未认出」的构成：框内无头 vs 头没过门限；
   并对「框内无头」的框用本地检测器复检（0 API），判断是检测漏检还是 C 框本身不是人。"""
import io
import json
import os
import sys
import types
import importlib.machinery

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
from PIL import Image

import step06_heads as S06

OUT = 'data/tmp/interp5c'
D = json.load(io.open(os.path.join(OUT, 'd_layer.json'), encoding='utf-8'))
HENS = json.load(io.open(os.path.join(OUT, 'head_ens_all.json'), encoding='utf-8'))
GATE = json.load(io.open('data/tmp/id_ens.jsonl.summary.json', encoding='utf-8'))['gate']
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
ocr = {json.loads(l)['page']: json.loads(l) for l in
       io.open('data/ocr.jsonl', encoding='utf-8') if l.strip()}

nobody = [m for m in D if m.get('identity_src') == '未认出' and not m.get('head_match')]
below = [m for m in D if m.get('identity_src') == '未认出' and m.get('head_match')]
fail = [m for m in D if m.get('identity_src') == '未认出' and m.get('head_match')
        and not m.get('near_miss')]
print('未认出 %d 条 = 框内无头 %d + 有头但没过门限 %d（其中擦线 1 已单列）'
      % (len(nobody) + len(below), len(nobody), len(below)))
print('\n【A】框内无头 %d 条（按面积从大到小）：' % len(nobody))
for m in sorted(nobody, key=lambda x: -(x['bbox'][2] - x['bbox'][0]) * (x['bbox'][3] - x['bbox'][1])):
    w = m['bbox'][2] - m['bbox'][0]
    h = m['bbox'][3] - m['bbox'][1]
    print('   p%-4d %-4s 框[%4.0f,%4.0f,%4.0f,%4.0f] %3.0f×%3.0f  裁图最像=%s%s'
          % (m['page'], m['ref'], m['bbox'][0], m['bbox'][1], m['bbox'][2], m['bbox'][3], w, h,
             m.get('best'), (' z=%s' % m.get('score')) if m.get('score') is not None else ''))
print('\n【B】有头但没过门限 %d 条：' % len(below))
for m in below:
    r0 = HENS.get(m.get('head_match')) or {}
    print('   p%-4d %-4s 头=%s 判定=%s' % (m['page'], m['ref'],
                                        os.path.basename(m.get('head_match') or ''),
                                        r0.get('txt')))

# 复检面积最大的若干「框内无头」框：本地检测器是否能在框内找到脸
sample = sorted(nobody, key=lambda x: -(x['bbox'][2] - x['bbox'][0])
                * (x['bbox'][3] - x['bbox'][1]))[:10]
print('\n【C】本地检测器复检面积最大的 %d 个「框内无头」框（0 API）：' % len(sample))
for m in sample:
    pg = m['page']
    im = Image.open(idx[pg]['file']).convert('RGB')
    W, H = im.size
    bb = m['bbox']
    crop = im.crop((int(bb[0] / 1000 * W), int(bb[1] / 1000 * H),
                    int(bb[2] / 1000 * W), int(bb[3] / 1000 * H)))
    c3 = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
    boxes, scores = S06.detect_tiled(c3, 0.25)
    kept = S06.filter_boxes(boxes, scores, c3.size[0], c3.size[1])
    hi = [k for k in kept if k[4] >= 0.50]
    # 该框覆盖了多少 OCR 行（若是气泡/文字框，行会很多）
    lines = [l for l in (ocr.get(pg) or {}).get('lines') or []
             if bb[0] <= (l['norm'][0] + l['norm'][2]) / 2 <= bb[2]
             and bb[1] <= (l['norm'][1] + l['norm'][3]) / 2 <= bb[3]]
    print('   p%-4d %-4s 框 %.0f×%.0f → 检出 %d 个（≥0.5 的 %d 个，最高 %.2f）｜ 框内 OCR 行 %d 条 %s'
          % (pg, m['ref'], bb[2] - bb[0], bb[3] - bb[1], len(kept), len(hi),
             max([k[4] for k in kept], default=0), len(lines),
             '← 文字很多，可能根本不是人' if len(lines) >= 4 else ''))
