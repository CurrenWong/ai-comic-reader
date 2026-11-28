# -*- coding: utf-8 -*-
"""抽查台词精校结果：OCR vs VLM 抄录对照。"""
import io
import json
import os

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
ocr = {}
for l in io.open('data/ocr.jsonl', encoding='utf-8'):
    if l.strip():
        r = json.loads(l)
        ocr[r['page']] = r
for pg in (48, 236, 957):
    p = 'data/tmp/interp5c/text_fix/p%04d.json' % pg
    if not os.path.exists(p):
        continue
    d = json.load(io.open(p, encoding='utf-8'))
    print('\n===== p%d =====' % pg)
    o = {}
    for i, ln in enumerate(ocr[pg].get('lines') or []):
        t = (ln.get('text') or '').strip()
        if t:
            o[str(i)] = t
    for k in sorted(d['lines'], key=lambda x: int(x)):
        a, b = o.get(k, '（OCR无）'), d['lines'][k]
        mark = '  ' if a == b else '←改'
        print('%3s %-22s %-24s %s' % (k, a, b, mark))
    if d.get('extra'):
        print('补漏：%s' % ' | '.join(d['extra']))
