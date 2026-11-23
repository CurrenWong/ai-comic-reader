# -*- coding: utf-8 -*-
"""单点调试：玄离匹配为什么 0。"""
import io
import os

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
SEL = os.path.join(ROOT, 'tools', 'util', 'select_seeds.py')

src = io.open(SEL, encoding='utf-8').read()
ns = {'__file__': SEL, '__name__': 'sel_head'}
exec(compile(src, 'sel', 'exec'), ns)

parse, match, RULES = ns['parse'], ns['match'], ns['RULES']
print('\n玄离规则:', RULES['玄离'])

for f in ['chars/temp/heads_v4/0035_1_1.jpg',
          'chars/temp/heads_v4/0043_4_1.jpg',
          'chars/temp/heads_v4/0093_3_1.jpg']:
    d = ns['desc_of'].get(f, '')
    p = parse(d)
    print('\n%s  %s' % (os.path.basename(f), d))
    print('  parse →', p)
    print('  hair 允许?', p['hair'], p['hair'] in RULES['玄离']['hair'])
    print('  eyes 允许?', p['eyes'], p['eyes'] in RULES['玄离']['eye'])
    for k in RULES['玄离']['deny']:
        if k in d:
            print('  deny 命中:', k)
    for k in RULES['玄离']['need']:
        if k not in d:
            print('  need 缺失:', k)
    print('  match →', match('玄离', f))
    print('  在候选集?', f in ns['cands'])
