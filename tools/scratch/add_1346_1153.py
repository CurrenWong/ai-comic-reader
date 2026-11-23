# -*- coding: utf-8 -*-
"""登记：簇1346=老君(17张)、簇1153除4张外=玄离(12张)。并记录本轮学到的外观判据。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
LAOJUN = ['0035_2_1', '0035_3_1', '0088_3_1', '0088_4_2', '0236_5_1', '0305_6_2',
          '0347_3_3', '0347_4_2', '0411_3_2', '0412_4_1', '0583_3_1', '0643_1_1',
          '0651_3_1', '0739_4_1', '0897_1_1', '0958_3_1', '0964_4_3']
XUANLI = ['0090_3_3', '0100_4_2', '0304_2_1', '0304_4_1', '0304_5_1', '0304_7_1',
          '0386_2_1', '0596_5_1', '0747_3_1', '0875_3_1', '0892_4_1', '0944_2_1']
EXCL = ['0711_5_1', '1011_4_1', '1012_4_1', '1013_2_2']

desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file'].replace('\\', '/')] = h.get('desc') or ''

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
have = {e['file'] for p in PEOPLE for e in final['person'][p]['entries']}
n_add = 0
for person, names, src in (('老君', LAOJUN, '用户确认(簇1346)'),
                           ('玄离', XUANLI, '用户确认(簇1153)')):
    for n in names:
        f = H4 + n + '.jpg'
        if f in have:
            continue
        final['person'][person]['entries'].append(
            {'file': f, 'person': person, 'page': int(n[:4]),
             'desc': desc_of.get(f, ''), 'source': src, 'confirmed_panel': True})
        n_add += 1

for p in PEOPLE:
    d = final['person'][p]
    d['entries'].sort(key=lambda e: (e['page'] is None, e['page'] or 0))
    d['files'] = [e['file'] for e in d['entries']]
    d['n'] = len(d['entries'])
    d['pages'] = sorted({e['page'] for e in d['entries'] if e['page']})
    d['page_count'] = len(d['pages'])
final['total'] = sum(final['person'][p]['n'] for p in PEOPLE)

final['excluded_by_user'] = final.get('excluded_by_user', []) + [
    {'file': H4 + n + '.jpg', 'note': '用户指认簇1153中不是玄离'}
    for n in EXCL]
final['note'] = ('唯一真值表：清凝 %d / 老君 %d / 无限 %d / 玄离 %d = %d 条。'
                 % (final['person']['清凝']['n'], final['person']['老君']['n'],
                    final['person']['无限']['n'], final['person']['玄离']['n'],
                    final['total']))
json.dump(final, io.open('data/truth_final.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('新增 %d 条' % n_add)
for p in PEOPLE:
    print('  %-4s %3d 张 / %3d 页' % (p, final['person'][p]['n'],
                                      final['person'][p]['page_count']))
print('  合计 %d' % final['total'])
