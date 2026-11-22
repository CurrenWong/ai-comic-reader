# -*- coding: utf-8 -*-
"""读取「无限」的历史标注：named_无限.json / rule_无限.json 的 seeds、hits、pages。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

for fn in ('data/named_无限.json', 'data/rule_无限.json'):
    if not os.path.exists(fn):
        print(fn, '不存在')
        continue
    d = json.load(open(fn, encoding='utf-8'))
    print('\n==', fn, '类型', type(d).__name__)
    if isinstance(d, dict):
        for k, v in d.items():
            if isinstance(v, list):
                print('  %-10s %d 条' % (k, len(v)))
                if v:
                    print('     样例:', json.dumps(v[0], ensure_ascii=False)[:180])
            else:
                print('  %-10s %s' % (k, str(v)[:120]))
