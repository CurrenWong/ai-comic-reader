# -*- coding: utf-8 -*-
"""导出待命名清单 CSV（用 Excel 填名字，再导回）。

  python tools/util/export_to_name.py --min-pages 4 --limit 60
  → data/chars/to_name.csv

填完 name 列后：
  python tools/util/import_names.py
"""
import sys
import argparse
import csv
import json
import os


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

GAL = os.path.join(ROOT, 'data', 'chars', 'gallery.json')
OUT = os.path.join(ROOT, 'data', 'chars', 'to_name.csv')

ap = argparse.ArgumentParser()
ap.add_argument('--min-pages', type=int, default=4)
ap.add_argument('--limit', type=int, default=60)
a = ap.parse_args()

g = json.load(open(GAL, encoding='utf-8'))
ps = [p for p in g['persons'] if not p['name'] and len(p['pages']) >= a.min_pages]
ps.sort(key=lambda p: (-len(p['pages']), -p['n']))
ps = ps[:a.limit]

with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['pid', 'name', 'pages', '次数', '章节', '外观', '图1', '图2', '图3'])
    for p in ps:
        s = [x['file'] for x in p['samples']] + ['', '', '']
        w.writerow([p['pid'], '', len(p['pages']), p['n'], p['chapter'],
                    p['appearance'], s[0], s[1], s[2]])
print('导出 %d 条 -> %s' % (len(ps), OUT))
