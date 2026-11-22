# -*- coding: utf-8 -*-
"""列出 K06 全部成员（编号+描述+页），用于挑出混入的清凝。"""
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
cl = {c['id']: c for c in json.load(open('data/tmp/clusters_full.json', encoding='utf-8'))}
c = cl['K06']
print('K06 成员 %d，页 %s' % (c['n'], c['pages']))
for i, (f, d) in enumerate(zip(c['files'], c['descs']), 1):
    print('%2d  %-46s %s' % (i, d[:44], os.path.basename(f)))
