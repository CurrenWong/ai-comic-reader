# -*- coding: utf-8 -*-
"""把 pages.vlm.jsonl 里的失败记录挑出来，重跑这些页（并清理旧错误记录）。"""
import io
import json
import os
import subprocess
import sys

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
P = 'data/pages.vlm.jsonl'

rows, bad = [], []
for line in io.open(P, encoding='utf-8'):
    try:
        r = json.loads(line)
    except Exception:
        continue
    if 'error' in r or 'vlm' not in r:
        bad.append(r)
    else:
        rows.append(r)

print('总记录 %d，失败 %d' % (len(rows) + len(bad), len(bad)))
for r in bad[:12]:
    print('  %s  %s' % (r.get('file'), str(r.get('error'))[:70]))

with io.open(P, 'w', encoding='utf-8') as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('已清理失败记录，剩余 %d 条' % len(rows))
