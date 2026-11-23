# -*- coding: utf-8 -*-
"""探测 AK391/anime-face 仓库结构（raw 通道之前可用）。"""
import urllib.request

CANDS = [
    'https://raw.githubusercontent.com/AK391/anime-face/master/README.md',
    'https://raw.githubusercontent.com/AK391/anime-face/main/README.md',
    'https://raw.githubusercontent.com/AK391/anime_face/master/README.md',
    'https://raw.githubusercontent.com/AK391/anime-face/master/hubconf.py',
    'https://raw.githubusercontent.com/AK391/anime-face/master/models/__init__.py',
]
for u in CANDS:
    try:
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
        d = urllib.request.urlopen(req, timeout=25).read().decode('utf-8', 'ignore')
        print('OK %s  (%d 字节)' % (u, len(d)))
        if 'README' in u:
            print('   ', d[:400].replace('\n', ' | '))
    except Exception as e:
        print('失败 %s : %s' % (u, str(e)[:60]))
