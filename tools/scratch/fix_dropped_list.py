# -*- coding: utf-8 -*-
"""补回 dropped_no_v4 清单（第二次清理运行把它覆盖成空了），并校验清理结果。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

LEGACY = [('0230_2_1', 230), ('0219_1_1', 219), ('0514_2_1', 514),
          ('0512_5_1', 512), ('0514_4_1', 514), ('0542_5_1', 542)]

final = json.load(open('data/truth_final.json', encoding='utf-8'))
final['dropped_no_v4'] = [
    {'file': 'chars/heads/p%s.jpg' % n, 'page': pg,
     'reason': 'heads_v4 无同格对应；按「head 用 v4 覆盖」不纳入（原图已移入 _trash/）'}
    for n, pg in LEGACY]
final['note'] = ('唯一真值表（只用 heads_v4）：清凝/老君/玄离 各 10 张（用户确认图）＋ '
                 '无限 18 张（用户点名 heads_v4 14 张 + 上传参考图 4 张）。'
                 '另有 6 张用户点名图仅存在于旧目录 chars/heads，见 dropped_no_v4。')
json.dump(final, open('data/truth_final.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

PEOPLE = ['清凝', '老君', '无限', '玄离']
print('真值表：')
for p in PEOPLE:
    print('  %-4s %2d 张' % (p, final['person'][p]['n']))
print('  合计 %d，未纳入 %d' % (final['total'], len(final['dropped_no_v4'])))

print('\n目录检查：')
for d in ['chars/temp/heads_v4', 'chars/heads', 'chars/gallery', 'chars/temp/thumbs',
          'chars/temp/sheets', 'chars/temp/heads_new', 'chars/temp/heads_v2',
          'chars/temp/heads_v3', 'chars/temp/heads_pB', 'data/_superseded', '_trash']:
    if os.path.isdir(d):
        n = len(os.listdir(d))
        sz = sum(os.path.getsize(os.path.join(r, f))
                 for r, _, fs in os.walk(d) for f in fs)
        print('  %-24s 存在  %5d 项  %7.1f MB' % (d, n, sz / 1024 / 1024))
    else:
        print('  %-24s 已不存在' % d)

print('\nchars/ 与 data/ 顶层：')
print('  chars/ : %s' % sorted(os.listdir('chars')))
d = [x for x in sorted(os.listdir('data')) if not x.startswith('tmp')]
print('  data/  : %s' % d)
print('  data/tmp/ : %s' % sorted(os.listdir('data/tmp'))[:20])
