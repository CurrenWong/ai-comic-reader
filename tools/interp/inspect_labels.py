# -*- coding: utf-8 -*-
"""打印某页（或全部）人物框在口径 A 下的最终标签。用法：python show_labels.py 718"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
D = json.load(io.open('data/tmp/interp5c/d_layer.json', encoding='utf-8'))
pages = [int(x) for x in (sys.argv[1:] or ['48', '236', '718', '875', '957'])]
for pg in pages:
    print('=== p%d ===' % pg)
    for m in sorted([x for x in D if x['page'] == pg],
                    key=lambda x: int(str(x['ref'])[1:] or 0)):
        print('  %-4s %-32s ｜ 头框=%s ｜ 裁图旧判=%s（仅参考）'
              % (m['ref'], m.get('label'), os.path.basename(m.get('head_match') or '—'),
                 m.get('crop_char') or '无'))
