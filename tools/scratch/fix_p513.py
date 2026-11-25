# -*- coding: utf-8 -*-
"""用户更正：无限里的 p513 其实是清凝 → 移回清凝。先列出 p513 全部头图及归属，再改。"""
import io
import json
import os
import shutil
from datetime import datetime

os.chdir(r'D:\Project\AI_comic_reader')
TP = 'data/truth_final.json'
shutil.copy2(TP, 'data/tmp/truth_final.before_p513_fix.json')
T = json.load(io.open(TP, encoding='utf-8'))

owner = {}
for p, v in T['person'].items():
    for e in v['entries']:
        owner[e['file']] = p

print('=== p513 上的全部头图及当前归属 ===')
for f in sorted(os.listdir('chars/temp/heads_v4')):
    if f.startswith('0513_'):
        path = 'chars/temp/heads_v4/' + f
        print('  %-22s %s' % (f, owner.get(path, '（不在五人表内）')))

print('\n=== 无限里 page=513 的条目 ===')
tgt = [e for e in T['person']['无限']['entries'] if e.get('page') == 513]
for e in tgt:
    print('  ', e['file'], '| desc:', (e.get('desc') or '')[:40], '| source:', e.get('source'))
assert len(tgt) == 1, '预期恰好 1 条，实际 %d' % len(tgt)
e = tgt[0]

# 移动：无限 → 清凝
T['person']['无限']['entries'].remove(e)
e2 = dict(e)
e2['person'] = '清凝'
e2['source'] = '用户更正(2026-11-25：原判无限，实为清凝)'
e2['confirmed_panel'] = True
T['person']['清凝']['entries'].append(e2)

for p, v in T['person'].items():
    seen, ents = set(), []
    for x in v['entries']:
        if x['file'] in seen:
            continue
        seen.add(x['file'])
        ents.append(x)
    v['entries'] = ents
    v['files'] = [x['file'] for x in ents]
    v['n'] = len(ents)
    pgs = sorted(set(x['page'] for x in ents if isinstance(x.get('page'), int)))
    v['pages'] = pgs
    v['page_count'] = len(pgs)

T['total'] = sum(v['n'] for v in T['person'].values())
T['built'] = datetime.now().strftime('%Y-%m-%d %H:%M')
T['note'] = (T.get('note', '') + ' | 2026-11-25 用户更正：0513_5_1.jpg 由「无限」改判「清凝」'
             '（p513 上两张头图分别属清凝与原无限）。').strip(' |')
json.dump(T, io.open(TP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('\n=== 改后 ===')
for p, v in T['person'].items():
    print('  %-4s n=%-3d 页数=%d' % (p, v['n'], v['page_count']))
print('total=%d  Σn=%d  %s' % (T['total'], sum(v['n'] for v in T['person'].values()),
      '✓' if T['total'] == sum(v['n'] for v in T['person'].values()) else '❌'))
print('清凝 p513 条目：', [x['file'] for x in T['person']['清凝']['entries']
                     if x.get('page') == 513])
print('无限 p513 条目：', [x['file'] for x in T['person']['无限']['entries']
                     if x.get('page') == 513] or '（已无 ✓）')
