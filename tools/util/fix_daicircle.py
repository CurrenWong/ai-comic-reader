# -*- coding: utf-8 -*-
"""修正：戴「大圆/圆环」耳饰的是老君，不是无限。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

names = json.load(open('data/names_k.json', encoding='utf-8'))
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))

wx = pf.get('无限', [])
lj = pf.setdefault('老君', [])
moved = []
keep = []
for f in wx:
    d = ''
    for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            if h['file'] == f:
                d = h.get('desc') or ''
                break
        if d:
            break
    if ('大圆' in d or '圆环' in d):
        moved.append((f, d))
        if f not in lj:
            lj.append(f)
    else:
        keep.append(f)

pf['无限'] = keep
names['无限']['files'] = [f for f in names.get('无限', {}).get('files', [])
                          if f in keep]
json.dump(names, open('data/names_k.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(pf, open('data/names_k_files.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('移出无限：')
for f, d in moved:
    print('   %s  %s' % (os.path.basename(f), d[:40]))
print('无限 %d 张，老君 %d 张' % (len(pf['无限']), len(pf['老君'])))
