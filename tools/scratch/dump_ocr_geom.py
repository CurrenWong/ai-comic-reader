# -*- coding: utf-8 -*-
"""打印 p48 的 OCR 行几何（norm 坐标），用于设计气泡分组规则。"""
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
vp = {}
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    vp[r['file']] = r.get('vlm') or {}
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
pg = 48
print('文件:', idx[pg]['file'])
print('\n--- 格 ---')
for p in vp[idx[pg]['file']]['panels']:
    print('  格%s bbox=%s action=%s' % (p.get('id'), p.get('bbox'), (p.get('action') or '')[:28]))
print('\n--- OCR 行 ---')
for i, ln in enumerate(ocr[pg]['lines']):
    t = (ln.get('text') or '').strip()
    if not t:
        continue
    n = ln.get('norm')
    b = ln.get('box')
    print('  %3d norm=%s box=%s  %s' % (i, n, b, t))
