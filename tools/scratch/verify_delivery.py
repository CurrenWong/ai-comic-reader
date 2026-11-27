# -*- coding: utf-8 -*-
"""交付核对：dup_of 标记、模板定位数、备份、产物大小。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]
dup = [(r['page'], os.path.basename(h['file']), os.path.basename(h['dup_of']))
       for r in rows for h in (r.get('heads') or []) if h.get('dup_of')]
tm = sum(1 for r in rows for h in (r.get('heads') or [])
         if str(h.get('bbox_page_src', '')).startswith('template'))
print('dup_of 标记 %d 条：' % len(dup))
for d in sorted(dup):
    print('   p%-4d %-16s ← %s' % d)
print('template_match 定位 %d 个 ｜ 备份存在 %s'
      % (tm, os.path.exists('data/tmp/heads_v4.jsonl.bak_before_tm')))
for f in ['data/tmp/interp5c/p0957_解读框版v2.jpg', 'data/tmp/interp5c/五页解读框版v2.zip',
          'data/tmp/interp5c/p0957_下半_放大.jpg',
          'docs/png/五页解读流程测试_完整重跑.png']:
    print('  %-48s %d KB' % (f, os.path.getsize(f) // 1024))
