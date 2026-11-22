# -*- coding: utf-8 -*-
"""查某个 pid 或某页对应的图鉴条目。"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

g = json.load(open(os.path.join(ROOT, 'data', 'chars', 'gallery.json'), encoding='utf-8'))
mode, val = sys.argv[1], sys.argv[2]
if mode == 'page':
    p = int(val)
    for x in g['persons']:
        if p in x['pages']:
            print('%-12s %-8s %-6s %2d页 %2d次  %s'
                  % (x['pid'], x['chapter'][:6], x['name'] or '-', len(x['pages']), x['n'], x['appearance'][:50]))
else:
    for x in g['persons']:
        if x['pid'] == val:
            print(json.dumps(x, ensure_ascii=False, indent=1))
