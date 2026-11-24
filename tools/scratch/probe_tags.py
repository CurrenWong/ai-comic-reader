# -*- coding: utf-8 -*-
"""下载 WD tagger 的标签表，查本作角色是否有 Danbooru 角色标签。"""
import csv
import io
import os
import urllib.request

os.makedirs(r'D:\Project\AI_comic_reader\data\tmp', exist_ok=True)
URLS = [
    ('https://huggingface.co/SmilingWolf/wd-eva02-large-tagger-v3/resolve/main/selected_tags.csv'),
    ('https://huggingface.co/SmilingWolf/wd-eva02-large-tagger-v3/resolve/main/tags.json'),
]
out = {}
for u in URLS:
    name = u.rsplit('/', 1)[-1]
    p = os.path.join(r'D:\Project\AI_comic_reader\data\tmp', name)
    try:
        if not os.path.exists(p):
            urllib.request.urlretrieve(u, p)
        out[name] = p
        print('OK  %-20s %d bytes' % (name, os.path.getsize(p)))
    except Exception as e:
        print('FAIL %-20s %s' % (name, str(e)[:80]))

p = out.get('selected_tags.csv')
if p:
    rows = list(csv.reader(io.open(p, encoding='utf-8')))
    hdr = rows[0]
    body = rows[1:]
    print('\n表头:', hdr, ' 共', len(body), '个标签')
    names = [(r[0], r[3] if len(r) > 3 else '') for r in body]
    # 角色标签：Danbooru 命名规范是 snake_case
    char_like = [(n, c) for n, c in names if '_' in n and n.count('_') >= 1]
    print('含下划线（多为角色/作品名）的标签:', len(char_like))
    kw = ['ren', 'xiao', 'wu_xian', 'wuxian', 'huang', 'shou', 'nezha', 'yao',
          'heizhi', 'luo', 'cat', 'fox', 'qingsi', 'qingning', 'laojun',
          'xuanli', 'wuxian', 'bai', 'ling', 'jiao', 'shin', 'yin', 'chen']
    hits = [(n, c) for n, c in names if any(k in n.lower() for k in kw)]
    print('\n关键词命中 %d 个：' % len(hits))
    for n, c in hits[:60]:
        print('   %-34s %s' % (n, c[:70]))
