# -*- coding: utf-8 -*-
"""登记用户确认：1346 = 老君（17 张）、1153 除 4 张外 = 玄离（12 张）。

登记前先查同一格内是否有冲突（0964_4_* 既出现在无限锚点也出现在本次老君簇）。
"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']

desc_of = {}
pages = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        k = h['file'].replace('\\', '/')
        desc_of[k] = h.get('desc') or ''
        pages[int(r['page'])] = r['heads']

# 同格冲突检查：老君新增里是否有与已有锚点同「页_格」
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
have = {e['file']: p for p in PEOPLE for e in final['person'][p]['entries']}
ADD_LAOJUN = ['0035_2_1', '0035_3_1', '0088_3_1', '0088_4_2', '0236_5_1', '0305_6_2',
              '0347_3_3', '0347_4_2', '0411_3_2', '0412_4_1', '0583_3_1', '0643_1_1',
              '0651_3_1', '0739_4_1', '0897_1_1', '0958_3_1', '0964_4_3']
EXCL = ['0711_5_1', '1011_4_1', '1012_4_1', '1013_2_2']
ADD_XUANLI = ['0090_3_3', '0100_4_2', '0304_2_1', '0304_4_1', '0304_5_1',
              '0304_7_1', '0386_2_1', '0596_5_1', '0747_3_1', '0875_3_1',
              '0892_4_1', '0944_2_1']

print('=== 同格冲突检查 ===')
for name in ADD_LAOJUN + ADD_XUANLI:
    f = H4 + name + '.jpg'
    panel = '_'.join(name.split('_')[:2])
    same = [k for k in have if os.path.basename(k).startswith(panel + '_')]
    if same:
        print('  面板 %s：本次登记 %s(%s)，已有锚点 %s'
              % (panel, name, '老君' if name in ADD_LAOJUN else '玄离',
                 [(os.path.basename(k), have[k]) for k in same]))
        for k in same + [f]:
            print('      %-18s %s' % (os.path.basename(k), desc_of.get(k, '')[:70]))
print('（无输出=无冲突）')
