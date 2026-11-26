# -*- coding: utf-8 -*-
"""把头图墙的核对结果灌回（更新 rerun_heads_meta.json + 归档到新名字目录 + 出新角色候选）。
用法：python tools/scratch/apply_wall_verdicts.py 判定.json
判定.json：{"H014": "索灵", "清凝 2-4": "索灵", "H027": "不属于五人", "H033": "框错"}
"""
import io
import json
import os
import shutil
import sys
from collections import defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/pilot5'
META = json.load(io.open(os.path.join(OUT, 'rerun_heads_meta.json'), encoding='utf-8'))
ITEMS = json.load(io.open(os.path.join(OUT, 'wall_items.json'), encoding='utf-8'))
by_id = {x['id']: x for x in ITEMS}
by_pos = {('%s %s' % (x['group'], x['pos'])): x for x in ITEMS}

path = sys.argv[1] if len(sys.argv) > 1 else 'data/tmp/pilot5/verdicts.json'
verdict = json.load(io.open(path, encoding='utf-8'))
changed, newchars = [], defaultdict(list)
for k, v in verdict.items():
    it = by_id.get(k.strip()) or by_pos.get(' '.join(k.split()))
    if not it:
        print('跳过（找不到）：%s' % k)
        continue
    old = it['group']
    for m in META:
        if m['tag'] == it['tag'] and m['panel'] == it['panel'] and m['h'] == it['h']:
            m['name'] = None if v in ('不属于五人', '框错') else v
            m['user_verified'] = True
            m['old_name'] = old
    changed.append((it['id'], old, v))
    if v not in ('不属于五人', '框错', '未定'):
        newchars[v].append(it['id'])
    # 归档单张到头图目录
    src = it.get('crop')
    if src and os.path.exists(src):
        d = os.path.join(OUT, '头图单张', v)
        os.makedirs(d, exist_ok=True)
        shutil.copy2(src, os.path.join(d, os.path.basename(src)))
json.dump(META, io.open(os.path.join(OUT, 'rerun_heads_meta.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('已灌入 %d 条：' % len(changed))
for i, o, n in changed:
    print('  %s  %s → %s' % (i, o, n))
print('\n按新名字汇总（新角色候选）：')
for n, ids in sorted(newchars.items(), key=lambda x: -len(x[1])):
    print('  %-10s %d 张：%s' % (n, len(ids), '，'.join(ids)))
