# -*- coding: utf-8 -*-
"""核对 30 张明王候选与真值表现有四人的冲突，然后（无冲突则）写入明王。"""
import io
import json
import os
import shutil

os.chdir(r'D:\Project\AI_comic_reader')
T = 'data/truth_final.json'
t = json.load(io.open(T, encoding='utf-8'))
print('真值表顶层：%s' % list(t.keys()))
for k, v in t['person'].items():
    print('  %s 键=%s 条数=%d' % (k, list(v.keys()), len(v.get('files', []))))
print('total=%s  dropped_no_v4=%s  pending_confirm=%s'
      % (t.get('total'), len(t.get('dropped_no_v4', [])),
         str(t.get('pending_confirm'))[:200]))

ref2 = json.load(io.open('data/char_ext/明王_ref2.json', encoding='utf-8'))
top30 = [x[0] for x in ref2['top200'][:30]]
print('\n明王候选 30 张：%s' % ', '.join(top30))

now = {}
for k, v in t['person'].items():
    for f in v.get('files', []):
        now[os.path.basename(f.replace('\\', '/'))] = k
inheads = set(os.listdir('chars/temp/heads_v4'))
print('\n冲突检查：')
conf = []
for fn in top30:
    if fn in now:
        conf.append((fn, now[fn]))
    if fn not in inheads:
        print('  ⚠ %s 不在 heads_v4 里' % fn)
print('  与现有四人标签冲突 %d 张：%s' % (len(conf), conf))
dup = len(top30) - len(set(top30))
print('  候选内部重复 %d 张' % dup)

# 页分布（看是否落在明王登场区）
pgs = [int(f.split('_')[0]) for f in top30]
print('\n页分布：%s' % sorted(pgs))
late = [p for p in pgs if p >= 880]
print('  第 880 页以后（明王登场区）%d/30 ｜ 与明王台词页同页/相邻：%s'
      % (len(late), sorted({p for p in pgs if p in
                            {891, 892, 893, 894, 895, 918, 920, 952, 1008,
                             1020, 1026}})))
near = sorted({p for p in pgs if any(abs(p - q) <= 3 for q in
                                     [891, 892, 893, 894, 895, 918, 920, 952,
                                      1008, 1020, 1026])})
print('  与台词页相差 ≤3 页的：%s' % near)

if not conf and not dup:
    shutil.copy(T, T + '.bak_明王前')
    t['person']['明王'] = {
        'files': ['chars/temp/heads_v4/' + f for f in top30],
        'pages': sorted(set(pgs)),
        'source': '用户上传人物卡（media/2207131ceb7a45cc00887751.png 确认）'
                  '→ 卡片直检 top30，用户 2026-11-25 确认全对',
        'confirmed': '2026-11-25'}
    t['total'] = sum(len(v.get('files', [])) for v in t['person'].values())
    names = t['person']
    t['note'] = ('唯一真值表（只用 heads_v4 + 4 张上传参考图）：'
                 + ' / '.join('%s %d' % (k, len(v.get('files', [])))
                              for k, v in names.items())
                 + ' = %d。' % t['total'])
    t['built'] = '2026-11-25'
    json.dump(t, io.open(T, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\n✅ 已写入 %s' % T)
    print('   %s' % t['note'])
    print('   备份 %s.bak_明王前' % T)
else:
    print('\n❌ 有冲突/重复，未写入，请先裁决')
