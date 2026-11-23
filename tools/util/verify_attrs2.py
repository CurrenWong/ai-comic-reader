# -*- coding: utf-8 -*-
"""给指定簇号（含已命名的）算 v2 属性，用于验证准确性。"""
import io
import os
import sys

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'util'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

import cluster_attrs_v2 as v2  # noqa: E402

IDS = ['K019', 'K035', 'K047', 'K042', 'K046', 'K008', 'K018', 'K028', 'K003', 'K005']
clusters = {c['id']: c for c in
            __import__('json').load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}

todo = []
for cid in IDS:
    c = clusters.get(cid)
    if c:
        todo.append(c)

out = {}
for c in todo:
    r = v2.work(c)
    if r:
        out[r['id']] = r
        print('\n%s（%d 张 / %d 页）' % (r['id'], r['n'], len(r['pages'])))
        for k in sorted(r['attrs'], key=lambda x: int(x)):
            a = r['attrs'][k]
            print('   %s 发:%-14s 瞳:%-6s 饰:%-8s 耳:%-5s 配:%-6s | %s'
                  % (k, a.get('hair', ''), a.get('eyes', ''), a.get('wear', ''),
                     a.get('ears', ''), a.get('acc', ''), (a.get('summary') or '')[:26]))

__import__('json').dump(out, open('data/tmp/attrs_verify.json', 'w', encoding='utf-8'),
                         ensure_ascii=False, indent=1)
print('\n-> data/tmp/attrs_verify.json')
