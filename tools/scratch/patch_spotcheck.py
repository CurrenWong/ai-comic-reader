# -*- coding: utf-8 -*-
"""改善抽查卡：每人用多标签支撑度（取最大），阈值取该人已确认样本的 p20。"""
import io
import json
import os
import random

import numpy as np

p = r'D:\Project\AI_comic_reader\tools\util\spotcheck_direct.py'
s = io.open(p, encoding='utf-8').read()

s = s.replace("""CHAR_TAG = {'清凝': 'black_hair', '老君': 'headband',
            '无限': 'yellow_eyes', '玄离': 'purple_eyes'}""",
              """CHAR_TAGS = {'清凝': ['black_hair', 'hair_ribbon'],
             '老君': ['headband', 'hair_bun', 'grey_eyes'],
             '无限': ['yellow_eyes', 'green_eyes'],
             '玄离': ['purple_eyes', 'red_eyes', 'fangs']}""")
s = s.replace("""    vals = []
    for r in rows:
        if r['confirmed'] == p:
            vals.append(float(P[hidx[r['file']], tidx[CHAR_TAG[p]]]))
    THR[p] = float(np.percentile(vals, 20)) if vals else 0.0
    print('  %s：%s 的 p20 = %.3f（已确认 %d 张）'
          % (p, CHAR_TAG[p], THR[p], len(vals)))""",
              """    vals = []
    for r in rows:
        if r['confirmed'] == p:
            vals.append(max(float(P[hidx[r['file']], tidx[t]])
                            for t in CHAR_TAGS[p] if t in tidx))
    THR[p] = float(np.percentile(vals, 20)) if vals else 0.0
    print('  %s：支撑标签 %s 的 p20 = %.3f（已确认 %d 张）'
          % (p, '+'.join(CHAR_TAGS[p]), THR[p], len(vals)))""")
s = s.replace("    tag, thr = CHAR_TAG[p], THR[p]",
              "    tag, thr = '+'.join(CHAR_TAGS[p]), THR[p]")
s = s.replace("""        r['_support'] = float(P[gi, tidx[tag]])
        r['_tag'] = tag""",
              """        r['_support'] = max(float(P[gi, tidx[t]]) for t in CHAR_TAGS[p]
                            if t in tidx)
        r['_tag'] = tag""")
s = s.replace("""        d.text((x + 7, ty + 32), '%s=%.2f %s' % (tag, r['_support'],
                                                 '' if ok else '⚠ 证据不足'),""",
              """        d.text((x + 7, ty + 32), '支撑度 %.2f %s' % (r['_support'],
                                                 '' if ok else '⚠ 证据不足'),""")
s = s.replace("""    d.text((10, 42), '判定依据标签：%s（阈值 %.2f）｜  橙框 = 证据不足，请重点看；'
           '每格下方：文件名 / margin / 该标签后验' % (tag, thr),""",
              """    d.text((10, 42), '支撑标签：%s（阈值 %.2f）｜  橙框 = 证据不足，请重点看；'
           '每格下方：文件名 / margin / 支撑度' % (tag, thr),""")
s = s.replace("""    print('  %s：抽 %d 张，其中「%s」证据弱（<%.2f）的 %d 张'
          % (p, len(sel), tag, thr, len(weak)))""",
              """    print('  %s：抽 %d 张，其中「%s」支撑度弱（<%.2f）的 %d 张'
          % (p, len(sel), tag, thr, len(weak)))""")
io.open(p, 'w', encoding='utf-8').write(s)
print('patched spotcheck_direct.py')
