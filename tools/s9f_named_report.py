# -*- coding: utf-8 -*-
"""汇总人工确认的人物：把扫描命中 + 台词证据页合并成名单。

输入：data/user_names.json（人工映射）、data/named_<名字>.json（扫描）、data/head_names.json（台词证据）
输出：data/named_persons.json + data/named_persons.md
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(ROOT, 'data', 'user_names.json')
HN = os.path.join(ROOT, 'data', 'head_names.json')
ALIAS = {'李清凝': '清凝'}

users = json.load(open(MAP, encoding='utf-8'))
hn = json.load(open(HN, encoding='utf-8'))
ev_pages = {}
for v in hn.values():
    nm = ALIAS.get(v['name'], v['name'])
    ev_pages.setdefault(nm, set()).add(v['page'])

out = []
for name, info in users.items():
    scan_path = os.path.join(ROOT, 'data', 'named_%s.json' % name)
    scan = json.load(open(scan_path, encoding='utf-8')) if os.path.exists(scan_path) else {'hits': [], 'pages': []}
    pages = set(scan.get('pages') or []) | ev_pages.get(name, set())
    out.append({
        'name': name,
        'pids': info['pids'],
        'scan_pages': sorted(set(scan.get('pages') or [])),
        'evidence_pages': sorted(ev_pages.get(name, set())),
        'all_pages': sorted(pages),
        'hits': scan.get('hits', []),
        'note': info.get('note', ''),
    })

json.dump(out, open(os.path.join(ROOT, 'data', 'named_persons.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

lines = ['# 已确认人物（人工指认 + 机器扫描）', '']
for x in out:
    lines.append('## %s' % x['name'])
    lines.append('')
    lines.append('- 编号：%s' % ', '.join(x['pids']))
    lines.append('- 全页数：**%d 页**' % len(x['all_pages']))
    lines.append('- 扫描命中：%d 页 %s' % (len(x['scan_pages']), x['scan_pages']))
    lines.append('- 台词证据页：%s' % x['evidence_pages'])
    if x['note']:
        lines.append('- 备注：%s' % x['note'])
    lines.append('')
md = '\n'.join(lines)
open(os.path.join(ROOT, 'data', 'named_persons.md'), 'w', encoding='utf-8').write(md)
print(md)
