# -*- coding: utf-8 -*-
"""看那一页失败的具体错误。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(line)
    if 'error' in r:
        print(r['file'])
        print(r['error'][:600])
