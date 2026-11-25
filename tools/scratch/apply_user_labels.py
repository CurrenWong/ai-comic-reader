# -*- coding: utf-8 -*-
"""把用户对无限候选图的判定写入唯一真值表 data/truth_final.json。

用户 2026-11-25 判定：
  A 路：1/18/25/29 = 清凝；14/16/17/19/23/26 = 老君；其余 = 无限
  B 路：5/7/8/13/17/18/19 = 无限；其余 = 不是无限（记入 excluded_by_user，不再复审）
"""
import io
import json
import os
import shutil
from datetime import datetime

os.chdir(r'D:\Project\AI_comic_reader')
TP = 'data/truth_final.json'
shutil.copy2(TP, 'data/tmp/truth_final.before_user_labels.json')
T = json.load(io.open(TP, encoding='utf-8'))
C = json.load(io.open('data/tmp/wuxian_candidates.json', encoding='utf-8'))
byfile = {}
for x in C['A']:
    byfile['A%d' % (C['A'].index(x) + 1)] = x
for x in C['B']:
    byfile['B%d' % (C['B'].index(x) + 1)] = x

A_QINGNING = ['A1', 'A18', 'A25', 'A29']
A_LAOJUN = ['A14', 'A16', 'A17', 'A19', 'A23', 'A26']
B_WUXIAN = ['B5', 'B7', 'B8', 'B13', 'B17', 'B18', 'B19']

labels = {}
for k in ['A%d' % i for i in range(1, 31)]:
    if k in A_QINGNING:
        labels[k] = '清凝'
    elif k in A_LAOJUN:
        labels[k] = '老君'
    else:
        labels[k] = '无限'
for k in ['B%d' % i for i in range(1, 21)]:
    if k in B_WUXIAN:
        labels[k] = '无限'
negatives = [k for k, v in labels.items() if v is None]

# 文件 → 当前归属（查冲突/重复）
owner = {}
for p, v in T['person'].items():
    for e in v['entries']:
        owner[e['file']] = (p, e)

added, dup_same, conflict, unknown = [], [], [], []
for k in sorted(labels, key=lambda x: (x[0], int(x[1:]))):
    lab = labels[k]
    x = byfile[k]
    f = x['file']
    page = int(os.path.basename(f).split('_')[0])
    if f in owner:
        cur, _ = owner[f]
        if cur == lab:
            dup_same.append((k, f, lab))
        else:
            conflict.append((k, f, cur, lab))
        continue
    if not os.path.exists(f):
        unknown.append((k, f))
        continue
    v = T['person'][lab]
    e = {'file': f, 'person': lab, 'page': page, 'desc': '',
         'source': '用户标注(候选检索 %s 路，max=%.3f votes=%d)' % (k[0], x['max'], x['votes']),
         'confirmed_panel': True}
    v['entries'].append(e)
    v['files'].append(f)
    added.append((k, f, lab, page))
    owner[f] = (lab, e)

# 重算每人字段
for p, v in T['person'].items():
    seen, ents = set(), []
    for e in v['entries']:
        if e['file'] in seen:
            continue
        seen.add(e['file'])
        ents.append(e)
    v['entries'] = ents
    v['files'] = [e['file'] for e in ents]
    v['n'] = len(ents)
    pgs = sorted(set(e['page'] for e in ents if isinstance(e.get('page'), int)))
    v['pages'] = pgs
    v['page_count'] = len(pgs)
    nopage = [e['file'] for e in ents if not isinstance(e.get('page'), int)]
    if nopage:
        print('  [提示] %s 有 %d 条缺页码：%s' % (p, len(nopage), nopage[:5]))

T['total'] = sum(v['n'] for v in T['person'].values())
T['built'] = datetime.now().strftime('%Y-%m-%d %H:%M')
T['note'] = (T.get('note', '') + ' | 2026-11-25 用户对无限候选检索(A/B 路)逐张判定已并入：'
             '清凝+%d、老君+%d、无限+%d；B 路 %d 张判定为非五人已记入 excluded_by_user。'
             % (len([a for a in added if a[2] == '清凝']),
                len([a for a in added if a[2] == '老君']),
                len([a for a in added if a[2] == '无限']),
                len(negatives))).strip(' |')

# 非五人（B 路其余）记入 excluded_by_user
ex = T.setdefault('excluded_by_user', [])
if isinstance(ex, dict):
    ex.setdefault('files', [])
    ex = ex['files']
add_neg = []
for k in negatives:
    f = byfile[k]['file']
    if f not in owner:
        ex.append({'file': f, 'page': int(os.path.basename(f).split('_')[0]),
                   'reason': '用户判定：非五人中任何一人（候选检索 B 路复核）'})
        add_neg.append((k, f))

json.dump(T, io.open(TP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('新增 %d 条：' % len(added))
for k, f, lab, page in added:
    print('  %-4s %-42s %-4s p%s' % (k, f, lab, page))
print('已在表且判定一致（跳过 %d）：' % len(dup_same))
for k, f, lab in dup_same:
    print('  %-4s %-42s %s' % (k, f, lab))
if conflict:
    print('⚠️ 冲突（表里是别的角色，未自动改）：')
    for k, f, cur, lab in conflict:
        print('   %-4s %-42s 表里=%s 新判=%s' % (k, f, cur, lab))
if unknown:
    print('⚠️ 文件缺失：', unknown)
print('记入 excluded_by_user %d 张（B 路非无限）' % len(add_neg))
for k, f in add_neg:
    print('  %-4s %s' % (k, f))

print('\n写入后每人：')
for p, v in T['person'].items():
    print('  %-4s n=%-3d 页数=%-3d' % (p, v['n'], v['page_count']))
print('total=%d  Σn=%d  %s' % (T['total'], sum(v['n'] for v in T['person'].values()),
      '✓' if T['total'] == sum(v['n'] for v in T['person'].values()) else '❌'))
# 交叉检查：同一文件不能属于两个人
allf = {}
dup = []
for p, v in T['person'].items():
    for f in v['files']:
        if f in allf:
            dup.append((f, allf[f], p))
        allf[f] = p
print('跨角色重复：%s' % (dup or '无 ✓'))
