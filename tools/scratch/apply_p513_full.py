# -*- coding: utf-8 -*-
"""应用用户对 p513 全页的判定（横向顺序）：
   1=0513_2_1 老君 | 2=0513_3_1 无限 | 3=0513_3_2 清凝(已在表)
   4=0513_4_1 无限 | 5=0513_4_2 清凝 | 6=0513_5_1 清凝(已在表)
然后重渲染 + 重测 + 对照。
"""
import io
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime

os.chdir(r'D:\Project\AI_comic_reader')
TP = 'data/truth_final.json'
shutil.copy2(TP, 'data/tmp/truth_final.before_p513_full.json')
T = json.load(io.open(TP, encoding='utf-8'))

# 横向顺序（与发给用户的 p513.jpg 一致）
ORDER = ['0513_2_1', '0513_3_1', '0513_3_2', '0513_4_1', '0513_4_2', '0513_5_1']
LABEL = {'0513_2_1': '老君', '0513_3_1': '无限', '0513_3_2': '清凝',
         '0513_4_1': '无限', '0513_4_2': '清凝', '0513_5_1': '清凝'}

owner = {}
for p, v in T['person'].items():
    for e in v['entries']:
        owner[e['file']] = p

added, skipped = [], []
for k, name in enumerate(ORDER, 1):
    path = 'chars/temp/heads_v4/%s.jpg' % name
    lab = LABEL[name]
    if path in owner:
        cur = owner[path]
        skipped.append((k, name, cur, lab, '已归' + cur + ('（一致）' if cur == lab else '，冲突！')))
        if cur != lab:
            print('⚠️ 冲突：%s 表里=%s 新判=%s，需人工处理' % (name, cur, lab))
        continue
    e = {'file': path, 'person': lab, 'page': 513, 'desc': '',
         'source': '用户标注(p513 全页横向顺序第%d张，2026-11-25)' % k,
         'confirmed_panel': True}
    T['person'][lab]['entries'].append(e)
    T['person'][lab]['files'].append(path)
    added.append((k, name, lab))
    owner[path] = lab

for p, v in T['person'].items():
    seen, ents = set(), []
    for x in v['entries']:
        if x['file'] in seen:
            continue
        seen.add(x['file'])
        ents.append(x)
    v['entries'] = ents
    v['files'] = [x['file'] for x in ents]
    v['n'] = len(ents)
    pgs = sorted(set(x['page'] for x in ents if isinstance(x.get('page'), int)))
    v['pages'] = pgs
    v['page_count'] = len(pgs)

T['total'] = sum(v['n'] for v in T['person'].values())
T['built'] = datetime.now().strftime('%Y-%m-%d %H:%M')
T['note'] = (T.get('note', '') + ' | 2026-11-25 用户按 p513 全页横向顺序判定并全部入表'
             '（1老君/2、4无限/3、5、6清凝）。').strip(' |')
json.dump(T, io.open(TP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('新增 %d 条：' % len(added))
for k, n, lab in added:
    print('  第%d张 %-12s → %s' % (k, n, lab))
print('已在表：')
for k, n, cur, lab, note in skipped:
    print('  第%d张 %-12s %s' % (k, n, note))
print('\n改后：')
for p, v in T['person'].items():
    print('  %-4s n=%-3d 页数=%d' % (p, v['n'], v['page_count']))
print('total=%d  Σn=%d  %s' % (T['total'], sum(v['n'] for v in T['person'].values()),
      '✓' if T['total'] == sum(v['n'] for v in T['person'].values()) else '❌'))
print('p513 归属：', {n: owner.get('chars/temp/heads_v4/%s.jpg' % n, '?') for n in ORDER})

print('\n=== 重渲染 ===')
for s in ['tools/util/render_truth_md.py', 'tools/util/render_truth_final.py',
          'tools/util/truth_light.py']:
    r = subprocess.run([sys.executable, s], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    for l in (r.stdout or '').splitlines():
        if l.strip() and ('KB' in l or '生成' in l or '->' in l or '打包' in l):
            print('  ' + l.strip())

print('\n=== 召回复测 ===')
r = subprocess.run([sys.executable, 'tools/scratch/coverage_5chars_v3.py'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace')
for l in (r.stdout or '').splitlines():
    if l.startswith(('siglip:', 'clip:', 'dino:')) or '跨模型' in l:
        print('  ' + l.strip())

print('\n=== 同门限对照（补锚前 vs 现在）===')
r = subprocess.run([sys.executable, 'tools/scratch/compare_before_after.py'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace')
for l in (r.stdout or '').splitlines():
    if l.strip():
        print('  ' + l.strip())
