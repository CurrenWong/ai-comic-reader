# -*- coding: utf-8 -*-
"""复核种子：逐条检查是否满足该人物的硬规则，标出越界项。"""
import io
import json
import os
import re

os.chdir(r'D:\Project\AI_comic_reader')

desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

COLOR = ['蓝', '黑', '棕', '褐', '金', '银', '白', '灰', '绿', '红', '紫', '青', '粉']
RE_HAIR = re.compile(r'(深|浅|墨)?([' + ''.join(COLOR) + r'])(色)?\s*[^，。；]{0,4}?(发|头发)')
RE_EYE = re.compile(r'(深|浅|墨)?([' + ''.join(COLOR) + r'])(色)?\s*(瞳|眼|眸)')
RULES = json.load(open('data/tmp/seed_rules.json', encoding='utf-8')) \
    if os.path.exists('data/tmp/seed_rules.json') else None

seeds = json.load(open('data/truth_seeds.json', encoding='utf-8'))
HARD = {
    '清凝': {'hair': {'黑', '棕', '褐'}, 'deny': ['尖耳', '兽耳', '胡须', '络腮胡',
                                                  '白须', '长须', '绷带', '布带',
                                                  '额带', '头带', '白带', '黑带']},
    '老君': {'hair': {'蓝', '银'}, 'deny': ['尖耳', '兽耳', '绷带', '布带',
                                            '双马尾', '双髻']},
    '无限': {'hair': {'蓝', '银', '黑', '灰'}, 'deny': ['额带', '头带', '白带', '黑带',
                                                      '头巾', '尖耳', '兽耳', '双马尾',
                                                      '双髻', '齐刘海']},
    '玄离': {'hair': {'蓝', '黑', '灰'}, 'deny': ['额带', '头带', '白带', '黑带', '双马尾'],
             'need_any': ['尖耳', '兽耳']},
}

for person, items in seeds.items():
    print('\n===== %s =====' % person)
    hard = HARD[person]
    for it in items:
        d = it['desc']
        mh = RE_HAIR.search(d)
        hair = mh.group(2) if mh else '?'
        flags = []
        if hair not in hard['hair']:
            flags.append('发色%s越界' % hair)
        for k in hard.get('deny', []):
            if k in d:
                flags.append('含%s' % k)
        for k in hard.get('need_any', []):
            if k not in d:
                flags.append('缺%s' % k)
        mark = '✗ ' + '、'.join(flags) if flags else '✓'
        print('  %s p%-5d %s%s' % (mark, it['page'], d[:46],
                                   ('   ←' + it['desc'][:0]) if False else ''))
