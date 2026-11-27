# -*- coding: utf-8 -*-
"""23 个「框内无头」的框按"框内 OCR 行数 / 面积 / 裁图最像"分类，判断它们到底是什么。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
D = json.load(io.open('data/tmp/interp5c/d_layer.json', encoding='utf-8'))
ocr = {json.loads(l)['page']: json.loads(l) for l in
       io.open('data/ocr.jsonl', encoding='utf-8') if l.strip()}
nobody = [m for m in D if m.get('identity_src') == '未认出' and not m.get('head_match')]
buckets = {'文字块(≥3行)': [], '半文字(1-2行)': [], '纯画面(0行)': []}
for m in nobody:
    bb = m['bbox']
    ls = [l for l in (ocr.get(m['page']) or {}).get('lines') or []
          if bb[0] <= (l['norm'][0] + l['norm'][2]) / 2 <= bb[2]
          and bb[1] <= (l['norm'][1] + l['norm'][3]) / 2 <= bb[3]]
    k = '文字块(≥3行)' if len(ls) >= 3 else ('半文字(1-2行)' if ls else '纯画面(0行)')
    buckets[k].append((m, len(ls)))
for k, v in buckets.items():
    print('%s：%d 条' % (k, len(v)))
    for m, n in v:
        bb = m['bbox']
        print('   p%-4d %-4s %3.0f×%-4.0f 行%d ｜ 裁图最像=%s z=%s'
              % (m['page'], m['ref'], bb[2] - bb[0], bb[3] - bb[1], n, m.get('best'),
                 m.get('score')))
