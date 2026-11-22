# -*- coding: utf-8 -*-
"""列出 deepghs/anime_head_detection 的所有版本目录。"""
import json
import urllib.request
from collections import Counter

req = urllib.request.Request('https://huggingface.co/api/models/deepghs/anime_head_detection',
                             headers={'User-Agent': 'Mozilla/5.0'})
d = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
dirs = sorted({s['rfilename'].split('/')[0] for s in d['siblings']})
print('版本目录 %d 个：' % len(dirs))
for x in dirs:
    print('  ', x)
