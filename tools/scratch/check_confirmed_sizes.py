# -*- coding: utf-8 -*-
"""看 chars/heads/ 里 Q 簇成员文件的尺寸分布，区分「头部裁图」与「整格图」。"""
import json
import os

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

un = json.load(open('data/user_names.json', encoding='utf-8'))
graph = json.load(open('data/person_graph3.json', encoding='utf-8'))
persons = {p['id']: p for p in graph['persons']}

files = []
for p, v in un.items():
    for q in v.get('pids') or []:
        info = persons.get(q, {})
        files += [(p, q, f) for f in info.get('members', [])]
        if info.get('rep'):
            files.append((p, q + '*', info['rep']))
    files += [(p, '补入', f) for f in v.get('extra_members') or []]

print('%-4s %-8s %-22s %s' % ('人物', '簇', '文件', '尺寸'))
for p, q, f in files:
    if not os.path.exists(f):
        print('%-4s %-8s %-22s 缺失' % (p, q, os.path.basename(f)))
        continue
    im = Image.open(f)
    print('%-4s %-8s %-22s %s' % (p, q, os.path.basename(f), im.size))
