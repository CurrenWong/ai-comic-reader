# -*- coding: utf-8 -*-
"""从 data/truth_final.json 生成可读版 chars/真值表.md（不重建真值表本身）。"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

final0 = json.load(open('data/truth_final.json', encoding='utf-8'))
PEOPLE = list(final0['person'].keys())  # 动态：加角色不用改代码
final = json.load(open('data/truth_final.json', encoding='utf-8'))

L = ['# 真值表（唯一版）', '',
     '> 生成 %s' % final['built'],
     '> %s' % final['note'], '',
     '| 人物 | 头图 | 页数 | 页码 |', '|---|---|---|---|']
for p in PEOPLE:
    d = final['person'][p]
    pg = d['pages']
    L.append('| %s | %d | %d | %s |'
             % (p, d['n'], d['page_count'],
                ' '.join('p%d' % x for x in pg) if pg else '（上传参考图，无页码）'))
L.append('| **合计** | **%d** | | |' % final['total'])

for p in PEOPLE:
    d = final['person'][p]
    L += ['', '### %s（%d 张 / %d 页）' % (p, d['n'], d['page_count']), '']
    L.append('| 文件 | 页 | 来源 | 描述 |')
    L.append('|---|---|---|---|')
    for e in d['entries']:
        L.append('| `%s` | %s | %s | %s |'
                 % (e['file'], e['page'] or '—', e['source'], e['desc']))
    L.append('')

io.open('chars/真值表.md', 'w', encoding='utf-8').write('\n'.join(L))
print('生成 chars/真值表.md（%d 条）' % final['total'])
