# -*- coding: utf-8 -*-
"""登记簇 1108 = 老君（13 张）。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
FILES = ['0256_5_1', '0257_1_1', '0275_4_1', '0352_4_1', '0383_5_1', '0609_4_1',
         '0876_4_1', '0892_5_1', '0892_6_1', '0897_4_1', '0897_5_1', '0900_6_2',
         '0948_6_1']

desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file'].replace('\\', '/')] = h.get('desc') or ''

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
have = {e['file'] for p in PEOPLE for e in final['person'][p]['entries']}
n = 0
for f_ in FILES:
    f = H4 + f_ + '.jpg'
    if f in have or not os.path.exists(f):
        continue
    final['person']['老君']['entries'].append(
        {'file': f, 'person': '老君', 'page': int(f_[:4]),
         'desc': desc_of.get(f, ''), 'source': '用户确认(簇1108)',
         'confirmed_panel': True})
    n += 1
for p in PEOPLE:
    d = final['person'][p]
    d['entries'].sort(key=lambda e: (e['page'] is None, e['page'] or 0))
    d['files'] = [e['file'] for e in d['entries']]
    d['n'] = len(d['entries'])
    d['pages'] = sorted({e['page'] for e in d['entries'] if e['page']})
    d['page_count'] = len(d['pages'])
final['total'] = sum(final['person'][p]['n'] for p in PEOPLE)
nh4 = sum(1 for p in PEOPLE for e in final['person'][p]['entries']
          if e['file'].startswith('chars/temp/heads_v4/'))
final['note'] = ('唯一真值表：清凝 %d / 老君 %d / 无限 %d / 玄离 %d = 共 %d 条'
                 '（heads_v4 头图 %d 张 + 上传参考图 %d 张）。'
                 % (final['person']['清凝']['n'], final['person']['老君']['n'],
                    final['person']['无限']['n'], final['person']['玄离']['n'],
                    final['total'], nh4, final['total'] - nh4))
json.dump(final, io.open('data/truth_final.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('新增 %d 条（簇1108）' % n)
for p in PEOPLE:
    print('  %-4s %3d 张 / %3d 页' % (p, final['person'][p]['n'],
                                      final['person'][p]['page_count']))
print('  合计 %d' % final['total'])
