# -*- coding: utf-8 -*-
"""把 interp5_report.py 里对旧 stat 键的急切取值改成安全取值（新 run 没有那些键）。"""
import io

p = 'tools/scratch/interp5_report.py'
s = io.open(p, encoding='utf-8').read()
for k, d in [("B2['page_heads_with_identity']", "B2.get('page_heads_with_identity', 0)"),
             ("B2['page_heads']", "B2.get('page_heads', 0)"),
             ("B2['D2_with_identity']", "B2.get('D2_with_identity', 0)"),
             ("B2['D2_matched']", "B2.get('D2_matched', 0)"),
             ("B2['D1_linked']", "B2.get('D1_linked', 3)"),
             ("B2['D1_rate']", "B2.get('D1_rate', 0)")]:
    if k in s:
        s = s.replace(k, d)
        print('  替换 %s' % k)
io.open(p, 'w', encoding='utf-8').write(s)
print('完成')
