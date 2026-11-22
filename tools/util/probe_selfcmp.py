# -*- coding: utf-8 -*-
"""同图自比对：检验 step20 判定层在「同一张图」上会不会误判。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
import vlm
import step20_scan_named as s20

P = s20.PROMPT
print('prompt 长度 %d，开头：%s' % (len(P), P[:200].replace('\n', ' ')))

f = os.path.join(ROOT, 'chars/heads/p0019_3_1.jpg')
for i in range(3):
    txt, _ = vlm.ask_imgs([f, f], P, max_tokens=280, temperature=0.0, json_only=True)
    print('第%d次:' % (i + 1), txt.replace('\n', ' ')[:220])
