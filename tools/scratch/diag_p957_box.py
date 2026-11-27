# -*- coding: utf-8 -*-
"""诊断：新 run 下 p957 的 p7/p9/p10 到底拿到什么，以及报告脚本是否会把它们画出来。"""
import io
import json
import os
import re
from collections import defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
PAGE = int(os.environ.get('PG', '957'))
D = json.load(io.open('data/tmp/interp5c/d_layer.json', encoding='utf-8'))
print('=== d_layer.json 中 page=%d ===' % PAGE)
for m in D:
    if m.get('page') != PAGE:
        continue
    print(' %-4s 面板%-3s 人框[%.0f,%.0f,%.0f,%.0f] char=%s best=%s z=%s'
          % (m.get('ref'), m.get('panel'), m['bbox'][0], m['bbox'][1], m['bbox'][2], m['bbox'][3],
             m.get('char'), m.get('best'), m.get('score')))
    print('      head_match=%s how=%s dist=%s head_truth=%s head_ens=%s'
          % (m.get('head_match'), m.get('head_how'), m.get('head_dist'),
             m.get('head_truth'), m.get('head_ens')))

print('\n=== heads_v4.jsonl 中 page=%d 的头 ===' % PAGE)
rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]
for r in rows:
    if r['page'] != PAGE:
        continue
    for h in r.get('heads') or []:
        print(' %-14s panel%-3s bbox_page=%s bbox_in_panel=%s sc=%s src=%s'
              % (os.path.basename(h.get('file', '')), r.get('panel'), h.get('bbox_page'),
                 h.get('bbox_in_panel'), h.get('score'), h.get('src')))

print('\n=== report 脚本画身份用的字段 ===')
s = io.open('tools/scratch/interp5_report.py', encoding='utf-8').read()
for i, ln in enumerate(s.splitlines(), 1):
    if re.search(r'head_truth|head_ens|head_match|HID|char|名字|ref2name', ln):
        print(' %4d: %s' % (i, ln.rstrip()[:150]))
