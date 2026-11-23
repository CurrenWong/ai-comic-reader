# -*- coding: utf-8 -*-
"""为真值表里 6 张只有 chars/heads 旧版的条目，在 heads_v4 找同页同格对应。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

LEGACY = ['0230_2_1', '0219_1_1', '0514_2_1', '0512_5_1', '0514_4_1', '0542_5_1']
desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

H4 = 'chars/temp/heads_v4'
v4 = [f for f in os.listdir(H4) if f.endswith('.jpg')]
bypage = {}
for f in v4:
    bypage.setdefault(f[:4], []).append(f)

for name in LEGACY:
    page, panel, img = name.split('_')
    same_panel = sorted(f for f in bypage.get(page, []) if f.split('_')[1] == panel)
    print('%-12s 页 %s 格 %s —— heads_v4 同页 %d 张，同格 %d 张'
          % (name, page, panel, len(bypage.get(page, [])), len(same_panel)))
    for f in same_panel:
        print('       %-16s %s' % (f, desc_of.get(H4 + '/' + f, '')))
    if not same_panel:
        for f in sorted(bypage.get(page, []))[:6]:
            print('       同页其他: %-16s %s' % (f, desc_of.get(H4 + '/' + f, '')))
