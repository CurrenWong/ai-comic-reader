# -*- coding: utf-8 -*-
"""查用户点名的 11 个无限图：文件在哪、什么页、描述是什么。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

NAMES = ['p0228_1_1', 'p0230_2_1', 'p0219_1_1', 'p0220_4_1', 'p0514_2_1',
         'p0512_5_1', 'p0514_4_1', 'p0542_2_1', 'p0542_5_1', 'p0513_5_1',
         'p0514_2_1']

desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

seen = set()
for n in NAMES:
    if n in seen:
        print('%-14s （重复）' % n)
        continue
    seen.add(n)
    stem = n.lstrip('p')
    cands = ['chars/heads/%s.jpg' % n, 'chars/temp/heads_v4/%s.jpg' % stem,
             'chars/temp/heads_new/%s.jpg' % stem, 'chars/temp/heads_pB/%s.jpg' % stem,
             'chars/temp/heads_v3/%s.jpg' % stem, 'chars/temp/heads_v2/%s.jpg' % stem]
    hit = None
    for c in cands:
        if os.path.exists(c):
            hit = c
            break
    if not hit:
        print('%-14s 找不到！试过：%s' % (n, ' | '.join(cands[:3])))
        continue
    key = hit if hit.startswith('chars/temp/heads_v4') else None
    pg = page_of.get(key) if key else None
    ds = desc_of.get(key, '') if key else ''
    print('%-14s → %-38s p%-5s %s' % (n, hit, pg if pg else '?', ds[:44]))
