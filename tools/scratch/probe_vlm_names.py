# -*- coding: utf-8 -*-
"""扫 pages.vlm.jsonl 里五页的画面叙述，找角色名（独立于头图管线的语义信号）。"""
import io
import json
import os
import re

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
NAMES = ['清凝', '老君', '玄离', '无限', '明王', '郑夫人', '顾婕', '罗小白', '王元生', '玄离大人']
pages = {48, 236, 718, 875, 957}
recs = {}
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    for pg in pages:
        if r['file'] == idx[pg]['file']:
            recs[pg] = r.get('vlm') or {}
for pg in sorted(pages):
    v = recs.get(pg, {})
    print('\n===== p%d  %s =====' % (pg, idx[pg]['file']))
    for p in v.get('panels') or []:
        blob = json.dumps(p, ensure_ascii=False)
        hit = sorted({n for n in NAMES if n in blob})
        print('  格%s | action=%s | shot=%s | 名字:%s'
              % (p.get('id'), p.get('action'), p.get('shot'), '、'.join(hit) or '—'))
        for c in p.get('chars') or []:
            ap = c.get('appearance') or ''
            h = sorted({n for n in NAMES if n in ap})
            if h or c.get('name'):
                print('        char: %s' % json.dumps(c, ensure_ascii=False)[:200])
    extra = {k: v[k] for k in v.keys() if k != 'panels'}
    if extra:
        print('  其它字段: %s' % json.dumps(extra, ensure_ascii=False)[:600])
