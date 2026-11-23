# -*- coding: utf-8 -*-
"""把结构化属性汇总成命名表（CSV），供人工命名。"""
import io
import json
import os
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')

attrs = json.load(open('data/tmp/cluster_attrs_v2.json', encoding='utf-8'))
rows = []
for cid, r in attrs.items():
    items = r.get('attrs') or {}
    if not items:
        continue
    def top(field):
        c = Counter((v.get(field) or '').strip() for v in items.values()
                    if (v.get(field) or '').strip())
        return c.most_common(1)[0][0] if c else ''
    summ = Counter((v.get('summary') or '').strip() for v in items.values()
                   if (v.get('summary') or '').strip())
    rows.append({'id': cid, 'n': r['n'], 'pages': len(r['pages']),
                 'hair': top('hair'), 'eyes': top('eyes'), 'wear': top('wear'),
                 'ears': top('ears'), 'acc': top('acc'), 'mark': top('mark'),
                 'summary': summ.most_common(1)[0][0] if summ else '',
                 'pages_list': r['pages']})

rows.sort(key=lambda x: (-x['pages'], -x['n']))
with io.open('chars/命名表_属性.csv', 'w', encoding='utf-8-sig') as f:
    f.write('簇号,成员数,页数,发色发型,瞳色,头饰绑带,耳形,配饰,面部特征,概括,出现页,名字\n')
    for r in rows:
        f.write('%s,%d,%d,"%s","%s","%s","%s","%s","%s","%s","%s",\n'
                % (r['id'], r['n'], r['pages'], r['hair'], r['eyes'], r['wear'],
                   r['ears'], r['acc'], r['mark'], r['summary'],
                   ','.join(str(p) for p in r['pages_list'][:20])))
print('-> chars/命名表_属性.csv（%d 行）' % len(rows))
print('\n前 15 行预览：')
for r in rows[:15]:
    print('  %-6s %3d个 %3d页 | %-14s %-8s %-8s %-6s | %s'
          % (r['id'], r['n'], r['pages'], r['hair'][:14], r['eyes'][:8],
             r['wear'][:8], r['ears'][:6], r['summary'][:26]))
