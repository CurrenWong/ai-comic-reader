# -*- coding: utf-8 -*-
"""把 chapter 写进权威头图记录 data/heads_v4.jsonl（页号→章节名，来自 data/index.json）。
   这样所有下游步骤无须改动即可读（旧 heads.jsonl 本来就有 chapter 字段）。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
ent = json.load(io.open('data/index.json', encoding='utf-8'))['entries']
cm = {int(e['page']): e.get('chapter') for e in ent if e.get('page') is not None}
p = 'data/heads_v4.jsonl'
rows = [json.loads(l) for l in io.open(p, encoding='utf-8') if l.strip()]
n_fix = 0
for r in rows:
    if not r.get('chapter'):
        r['chapter'] = cm.get(int(r['page']))
        n_fix += 1
    r.setdefault('src', 'step06_heads')
    r.setdefault('heads_src', 'chars/temp/heads_v4')
with io.open(p, 'w', encoding='utf-8') as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('写入 chapter %d 条 / 共 %d 条；键 = %s' % (n_fix, len(rows), list(rows[0])))
miss = [r['page'] for r in rows if not r.get('chapter')]
print('仍缺 chapter 的页：%s' % (miss[:5] or '无'))
print('样例：p%d %s → %s' % (rows[5]['page'], rows[5].get('panel'), rows[5].get('chapter')))
