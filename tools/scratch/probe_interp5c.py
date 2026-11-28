# -*- coding: utf-8 -*-
"""探查 interp5c 各层 JSON 的结构与信息量，判断'完整解读'的可达粒度。"""
import io
import json
import os

B = r'D:\Project\AI_comic_reader\data\tmp\interp5c'


def load(n):
    return json.load(io.open(os.path.join(B, n), encoding='utf-8'))


for n in ['c_layer.json', 'd_layer.json', 'e_layer.json', 'stat.json', 'conflicts.json',
          'head_ens_all.json']:
    p = os.path.join(B, n)
    d = load(n)
    print('=' * 70)
    print(n, '| 类型:', type(d).__name__, '| 顶层键:', (list(d.keys())[:8] if isinstance(d, dict) else 'list[%d]' % len(d)))
    if isinstance(d, dict):
        for k in list(d.keys())[:3]:
            v = d[k]
            print('  键 %r -> %s' % (k, (list(v.keys())[:14] if isinstance(v, dict) else
                                         ('list[%d] %s' % (len(v), v[:2]) if isinstance(v, list) else str(v)[:120]))))

c = load('c_layer.json')
pages = c if isinstance(c, dict) else {}
for pk, pv in list(pages.items())[:1]:
    print('\n### 样例页 %s 的结构 ###' % pk)
    for k, v in pv.items():
        if isinstance(v, list):
            print('  %-16s list[%d]  样例: %s' % (k, len(v), json.dumps(v[0], ensure_ascii=False)[:400] if v else '空'))
        elif isinstance(v, dict):
            print('  %-16s dict{%s}' % (k, list(v.keys())[:12]))
        else:
            print('  %-16s %s' % (k, str(v)[:120]))
