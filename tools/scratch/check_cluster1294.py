# -*- coding: utf-8 -*-
"""核对簇 1294 的成员：找出 0247*、0302_3_2，以及没被拼图显示的那 3 张。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'

unk = json.load(io.open('data/clusters/unknown_clusters.json', encoding='utf-8'))
c = next(x for x in unk if x['cluster'] == 1294)
fs = sorted(c['files'])
print('簇 1294 成员 %d 张（JSON 里记录）' % len(fs))

shown = 12 * 6          # 拼图是 12 列 × 6 行
print('拼图最多显示 %d 张 → 未显示的 %d 张：' % (shown, len(fs) - shown))
for f in fs[shown:]:
    print('   %s' % f)

print('\n页 0247 上的成员：%s' % [os.path.basename(f) for f in fs
                                 if os.path.basename(f).startswith('0247')])
print('0302 上的成员：%s' % [os.path.basename(f) for f in fs
                            if os.path.basename(f).startswith('0302')])
cand = [os.path.basename(f) for f in fs if os.path.basename(f).startswith('0302_3_2')]
print('0302_3_2 是否在本簇：%s' % (cand or '不在'))
print('0302_3_2 文件是否存在：%s'
      % os.path.exists(H4 + '0302_3_2.jpg'))

print('\n全部成员：')
for i, f in enumerate(fs):
    print('  %2d %s' % (i + 1, os.path.basename(f)), end='')
    if (i + 1) % 4 == 0:
        print()
print()
