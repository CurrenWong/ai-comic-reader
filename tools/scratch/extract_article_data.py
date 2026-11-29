# -*- coding: utf-8 -*-
"""从 data/tmp/interp5c/五页解读_完整版.md 抽五页精确数字 → article_data.json"""
import json
import os
import re

ROOT = r'D:\Project\AI_comic_reader'
OUT = r'C:\Users\curre\.copaw\workspaces\J6c4mu\articles\comic-pages5'
os.makedirs(OUT, exist_ok=True)

md = open(os.path.join(ROOT, r'data/tmp/interp5c/五页解读_完整版.md'),
          encoding='utf-8').read()

# 逐页
pages = []
cur = None
for line in md.splitlines():
    m = re.match(r'^## \d+\. (p\d+)「(.+?)」第 (\d+) 页', line)
    if m:
        cur = {'id': m.group(1), 'title': m.group(2), 'page_no': int(m.group(3))}
        pages.append(cur)
        continue
    if cur is None:
        continue
    m = re.match(r'^`(.+?)` ｜ 场景 \*\*(.+?)\*\* · (.+?) ｜ 在场 (\d+) 人 ｜ (\d+) 格 / (\d+) 气泡 / (\d+) 行',
                 line)
    if m:
        cur.update(file=m.group(1), place=m.group(2), when=m.group(3),
                   n_people=int(m.group(4)), n_panels=int(m.group(5)),
                   n_bubbles=int(m.group(6)), n_lines=int(m.group(7)))
        continue
    m = re.match(r'^\*\*剧情要旨\*\*：(.+)$', line)
    if m:
        cur['summary'] = m.group(1).strip()
        continue
    m = re.match(r'^\*\*关键词\*\*：(.+)$', line)
    if m:
        cur['keywords'] = m.group(1).strip()
        continue
    m = re.match(r'^### \d+\.4 本页身份一览.*', line)
    if m:
        cur['_in_ident'] = True
        continue
    if cur.get('_in_ident'):
        m = re.match(r'^- ✅ 确认 (\d+)：(.+)$', line)
        if m:
            cur['confirmed_n'] = int(m.group(1))
            cur['confirmed'] = m.group(2).strip()
            continue
        m = re.match(r'^- 🟡 疑似 (\d+)：(.+)$', line)
        if m:
            cur['suspect_n'] = int(m.group(1))
            cur['suspect'] = m.group(2).strip()
            continue
        m = re.match(r'^- ⚪ 未认出 (\d+)：(.+)$', line)
        if m:
            cur['unrec_n'] = int(m.group(1))
            cur['unrec'] = m.group(2).strip()
            cur['_in_ident'] = False
            continue

stat = json.load(open(os.path.join(ROOT, r'data/tmp/interp5c/stat.json'), encoding='utf-8'))

print('=== 五页摘要 ===')
for p in pages:
    print('%-6s %-10s %s ｜ 在场%d人 ｜ %d格/%d气泡/%d行 ｜ 确认%s 疑似%s 未认出%s' % (
        p['id'], p.get('title', ''), p.get('place', ''), p.get('n_people', 0),
        p.get('n_panels', 0), p.get('n_bubbles', 0), p.get('n_lines', 0),
        p.get('confirmed_n', '?'), p.get('suspect_n', '?'), p.get('unrec_n', '?')))
    print('      要旨：%s' % p.get('summary', '')[:90])
    print('      确认：%s' % p.get('confirmed', ''))

tot = {k: sum(p.get(k, 0) for p in pages) for k in
       ('n_panels', 'n_bubbles', 'n_lines', 'n_people', 'confirmed_n', 'suspect_n', 'unrec_n')}
print('\n合计：%s' % tot)

data = {'pages': pages, 'totals': tot, 'stat': stat}
json.dump(data, open(os.path.join(OUT, 'article_data.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n已写 article_data.json')
