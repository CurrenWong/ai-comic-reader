# -*- coding: utf-8 -*-
"""把 Q49/Q62 并入玄离（有图为证），并注明来源不是人工点名。"""
import io
import json
import shutil
import time

os_ = __import__('os')
os_.chdir(r'D:\Project\AI_comic_reader')

P = 'data/user_names.json'
names = json.load(open(P, encoding='utf-8'))
shutil.copy2(P, P + '.bak-' + time.strftime('%Y%m%d-%H%M%S'))

v = names['玄离']
for pid in ('Q49', 'Q62'):
    if pid not in v['pids']:
        v['pids'].append(pid)
v['note'] = (v.get('note', '') +
             '；Q49(p97)/Q62(p157) 由助手按外观并入：黑卷发+尖耳+紫瞳+红绳+金环，'
             '与规则命中图一致（非人工点名，可撤销）').lstrip('；')

json.dump(names, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('玄离 pids ->', v['pids'])
