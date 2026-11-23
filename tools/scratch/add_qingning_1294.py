# -*- coding: utf-8 -*-
"""把簇 1294 里用户确认的 70 张清凝头图登记进唯一真值表。

用户原话：「除了 0247、0302-3-2 以外都是青凝」。
拼图实际只显示了前 72 张，最后 3 张（0858_4_2 / 0891_4_2 / 0945_2_1）未显示 → 记为待确认。
排除：0247_3_1（页 0247 唯一成员）、0302_3_2。
"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
EXCLUDE = {'0247_3_1.jpg', '0302_3_2.jpg'}
UNSEEN = ['0858_4_2.jpg', '0891_4_2.jpg', '0945_2_1.jpg']

desc_of = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file'].replace('\\', '/')] = h.get('desc') or ''

unk = json.load(io.open('data/clusters/unknown_clusters.json', encoding='utf-8'))
members = sorted(os.path.basename(f) for f in
                 next(x for x in unk if x['cluster'] == 1294)['files'])
print('簇 1294：%d 张' % len(members))

final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
have = {e['file'] for p in PEOPLE for e in final['person'][p]['entries']}

confirmed, pending = [], []
for m in members:
    f = H4 + m
    if m in EXCLUDE or f in have:
        continue
    e = {'file': f, 'person': '清凝', 'page': int(m[:4]),
         'desc': desc_of.get(f, ''), 'source': '用户确认(簇1294)',
         'confirmed_panel': True}
    (pending if m in UNSEEN else confirmed).append(e)

final['person']['清凝']['entries'] += confirmed
final['person']['清凝']['entries'].sort(key=lambda e: e['page'])
final['person']['清凝']['files'] = [e['file'] for e in
                                    final['person']['清凝']['entries']]
final['person']['清凝']['n'] = len(final['person']['清凝']['entries'])
pg = sorted({e['page'] for e in final['person']['清凝']['entries']})
final['person']['清凝']['pages'] = pg
final['person']['清凝']['page_count'] = len(pg)
final['total'] = sum(final['person'][p]['n'] for p in PEOPLE)
final['pending_confirm'] = [{'file': e['file'], 'person': '清凝',
                             'note': '簇1294 成员但拼图未显示（第73-75张），待确认'}
                            for e in pending]
final['excluded_by_user'] = [
    {'file': H4 + '0247_3_1.jpg', 'note': '用户指认「0247」不是清凝'},
    {'file': H4 + '0302_3_2.jpg', 'note': '用户指认不是清凝'},
    {'file': H4 + '0302_3_1.jpg', 'note': '0302_3_2 的同页同格邻图，一并存疑'}]
json.dump(final, io.open('data/truth_final.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

print('新登记清凝 %d 张；待确认 %d 张；排除 %d 张'
      % (len(confirmed), len(pending), len(EXCLUDE)))
for p in PEOPLE:
    print('  %-4s %3d 张 / %3d 页' % (p, final['person'][p]['n'],
                                      final['person'][p]['page_count']))
print('  合计 %d' % final['total'])
print('\n待确认：%s' % [e['file'] for e in pending])
