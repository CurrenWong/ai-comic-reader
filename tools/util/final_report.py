# -*- coding: utf-8 -*-
"""从 final_persons.json 生成可读报告。"""
import sys
import json
import os


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

F = json.load(open(os.path.join(ROOT, 'data', 'final_persons.json'), encoding='utf-8'))

lines = ['# 已确认人物 · 出场页表', '',
         '> 依据：你指认的聚类编号 + 三票人脸验证 + 台词证据。',
         '> 覆盖范围：当前已处理的 300 页（全书 1028 页的 29%）。', '']
for x in F:
    lines += ['## %s' % x['name'], '',
              '- 合计 **%d 页**' % len(x['pages']),
              '- 页号：%s' % '、'.join('p%d' % p for p in x['pages']),
              '- 其中台词证据页：%s' % ('、'.join('p%d' % p for p in x['evidence']) or '无'),
              '']
md = '\n'.join(lines)
open(os.path.join(ROOT, 'data', 'named_persons.md'), 'w', encoding='utf-8').write(md)
print(md)
