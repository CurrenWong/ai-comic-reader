# -*- coding: utf-8 -*-
"""盘点：人物描述与图片分别存在哪、各有多少。"""
import glob
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)


def count(d):
    if not os.path.isdir(d):
        return 0
    return sum(len(f) for _, _, f in os.walk(d))


print('== 图片 ==')
for d in ('chars/heads', 'chars/gallery', 'chars/refs'):
    print('%-16s %5d 张' % (d, count(d)))
sheets = len(glob.glob('chars/*.jpg'))
print('%-16s %5d 张（总览拼图）' % ('chars/*.jpg', sheets))

print('\n== 描述 / 索引 ==')
for f in ('data/heads.jsonl', 'data/panels.jsonl', 'data/person_graph3.json',
          'data/gallery.json', 'data/user_names.json', 'data/final_persons.json',
          'data/named_persons.json', 'data/casts2.json'):
    if os.path.exists(f):
        print('%-26s %8d B' % (f, os.path.getsize(f)))

print('\n== 人物图（person_graph3.json）前 3 人 ==')
g = json.load(open('data/person_graph3.json', encoding='utf-8'))
print('persons:', len(g['persons']))
for p in g['persons'][:3]:
    print('  %s  成员%d  页%d  %s' % (p['id'], len(p.get('members', [])),
                                     len(p.get('pages', [])), str(p.get('desc'))[:60]))

print('\n== 图鉴索引（gallery.json）前 2 条 ==')
if os.path.exists('data/gallery.json'):
    gj = json.load(open('data/gallery.json', encoding='utf-8'))
    items = gj if isinstance(gj, list) else gj.get('items', list(gj.values()))
    print('条数:', len(items))
    for it in items[:2]:
        print(' ', json.dumps(it, ensure_ascii=False)[:200])

print('\n== 人头记录（heads.jsonl）前 1 条 ==')
with io.open('data/heads.jsonl', encoding='utf-8') as fh:
    print(' ', fh.readline()[:300])

print('\n== user_names.json ==')
print(' ', json.dumps(json.load(open('data/user_names.json', encoding='utf-8')),
                      ensure_ascii=False)[:260])
