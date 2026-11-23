# -*- coding: utf-8 -*-
"""找 Qxx 簇号定义在哪，并做「用户确认版 vs 当前真值表」对照。"""
import glob
import json
import os
import re

os.chdir(r'D:\Project\AI_comic_reader')

print('=== 含 Qxx 的文件 ===')
for f in glob.glob('data/**/*.json', recursive=True) + glob.glob('data/*.jsonl'):
    try:
        s = open(f, encoding='utf-8').read()
    except Exception:
        continue
    n = len(re.findall(r'Q\d{2}', s))
    if n:
        print('  %-44s %d 处' % (f, n))

print('\n=== Q01 定义在哪 ===')
for f in glob.glob('data/**/*.json', recursive=True):
    try:
        s = open(f, encoding='utf-8').read()
    except Exception:
        continue
    if re.search(r'"Q0?1"\s*:', s) or '"id": "Q01"' in s:
        print('  命中', f)

un = json.load(open('data/user_names.json', encoding='utf-8'))
print('\n=== user_names.json 全文 ===')
for k, v in un.items():
    print('\n[%s]' % k)
    for kk, vv in v.items():
        if kk == 'note':
            continue
        print('   %-14s %s' % (kk, vv))
    print('   note: %s' % v.get('note', ''))
