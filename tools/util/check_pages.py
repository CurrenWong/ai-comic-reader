# -*- coding: utf-8 -*-
"""核对台里的已命名人物覆盖页数（独立校验，不解析整份 HTML）。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

f2p = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        f2p.setdefault(h['file'], int(r['page']))

named = json.load(open('data/names_k_files.json', encoding='utf-8'))
for name, fs in named.items():
    pages = sorted({f2p[f] for f in fs if f in f2p})
    print('%-4s %3d 张  %3d 页  %s' % (name, len(fs), len(pages),
                                       [p for p in pages[:12]]))
