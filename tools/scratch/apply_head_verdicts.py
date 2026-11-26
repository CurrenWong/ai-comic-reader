# -*- coding: utf-8 -*-
"""把「新认出头图确认清单」的判定灌回真值表。

用法：python tools/scratch/apply_head_verdicts.py 判定.json
判定.json（键=编号，也可用 "清凝 全对"）：
  {"清凝0003": "不是", "清凝0007": "不是", "无限0005": "老君", "玄离 全对": "确认"}
"""
import io
import json
import os
import subprocess
import sys
from collections import Counter

os.chdir(r'D:\Project\AI_comic_reader')
ITEMS = {it['id']: it for it in (json.loads(l) for l in
         io.open('data/tmp/newheads/items.jsonl', encoding='utf-8') if l.strip())}
verdict = json.load(io.open(sys.argv[1], encoding='utf-8'))
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
add, drop, retag = Counter(), Counter(), Counter()
whole = {k.split()[0]: v for k, v in verdict.items() if k.endswith('全对')}
for k, v in verdict.items():
    if k.endswith('全对'):
        for it in ITEMS.values():
            if it['char'] == k.split()[0] and v in ('确认', '是', '全对'):
                add[it['id']] = it
        continue
    it = ITEMS.get(k)
    if not it:
        print('  ! 未知编号 %s' % k)
        continue
    if v in ('不是', '否', '错'):
        drop[k] = it
    elif v in ('确认', '是', '对'):
        add[k] = it
    else:
        retag[k] = (it, v)


def put(char, f, page, desc):
    if char not in T['person']:
        print('  ! 未知角色 %s（跳过 %s）' % (char, f))
        return False
    v = T['person'][char]
    if f in v['files']:
        return False
    v['files'].append(f)
    v['entries'].append({'file': f, 'page': page, 'desc': desc,
                         'source': '用户确认(新认出头图)'})
    v['n'] = len(v['files'])
    v['pages'] = sorted({e['page'] for e in v['entries']})
    v['page_count'] = len(v['pages'])
    return True
n = 0
for k, it in list(add.items()) + [(k, v[0]) for k, v in retag.items()]:
    tgt = it['char'] if k in add else retag[k][1]
    if put(tgt, it['file'], it['page'], it.get('desc')):
        n += 1
T['total'] = sum(v['n'] for v in T['person'].values())
T['note'] = T.get('note', '') + ' ｜ 2026-11-26 灌入用户确认的新认出头图 %d 张' % n
for k, v in T['person'].items():
    v['n'] = len(v['files'])
    v['pages'] = sorted({e.get('page') for e in v['entries'] if e.get('page') is not None})
    v['page_count'] = len(v['pages'])
json.dump(T, io.open('data/truth_final.json', 'w', encoding='utf-8'), ensure_ascii=False,
          indent=1)
print('入表 %d 张 ｜ 否掉 %d ｜ 改判 %d' % (n, len(drop), len(retag)))
print('新口径：total=%d ｜ %s' % (T['total'], {k: v['n'] for k, v in T['person'].items()}))
for cmd in (['tools/util/render_truth_md.py'], ['tools/util/render_truth_final.py'],
            ['tools/util/verify_siglip.py']):
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    print('  %-34s rc=%d %s' % (cmd[0].split('/')[-1], r.returncode,
                                (r.stdout or '').strip().splitlines()[-1][:90]
                                if r.stdout else ''))
print('接着建议：python tools/pipeline/step06b_head_identity.py   # 重测身份覆盖')
