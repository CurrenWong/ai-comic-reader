# -*- coding: utf-8 -*-
"""从五页解读_完整版.md 的「逐格台本」抽每页代表性台词（带说话人与身份）。"""
import json
import os
import re

REPO = r'D:\Project\AI_comic_reader'
ART = r'C:\Users\curre\.copaw\workspaces\J6c4mu\articles\comic-pages5'
md = open(os.path.join(REPO, r'data/tmp/interp5c/五页解读_完整版.md'), encoding='utf-8').read()

lines = md.splitlines()
pages = []
cur = None
in_script = False
for ln in lines:
    m = re.match(r'^## \d+\. (p\d+)「(.+?)」', ln)
    if m:
        cur = {'id': m.group(1), 'title': m.group(2), 'quotes': []}
        pages.append(cur)
        in_script = False
        continue
    if cur is None:
        continue
    if re.match(r'^### \d+\.2 逐格台本', ln):
        in_script = True
        continue
    if in_script and re.match(r'^### \d+\.[345]', ln):
        in_script = False
        continue
    if in_script:
        m = re.match(r'^- (p\d+)（([^）]*)）\s*：「(.+?)」\s*$', ln)
        if m:
            cur['quotes'].append({'sp': m.group(1), 'ident': m.group(2),
                                  'text': m.group(3)})
            continue
        m = re.match(r'^- (未标注)\s*「(.+?)」', ln)
        if m:
            cur['quotes'].append({'sp': '—', 'ident': '未标注', 'text': m.group(2)})
            continue
        m = re.match(r'^- (p\d+)（([^）]*)）\s*<sub>（(.+?)）</sub>：「(.+?)」', ln)
        if m:
            cur['quotes'].append({'sp': m.group(1), 'ident': m.group(2) + '/' + m.group(3),
                                  'text': m.group(4)})

out = []
for p in pages:
    print('\n=== %s %s （%d 条台词）===' % (p['id'], p['title'], len(p['quotes'])))
    for q in p['quotes'][:60]:
        print('   %-4s (%s)：%s' % (q['sp'], q['ident'], q['text']))
    out.append(p)

json.dump(out, open(os.path.join(ART, 'quotes.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n已写 quotes.json')
