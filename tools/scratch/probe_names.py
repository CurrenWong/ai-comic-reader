# -*- coding: utf-8 -*-
"""扫描五页 C 层画面描述中的角色名，并与 D 层身份判定做交叉校验。"""
import io
import json
import os
import re

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
C = json.load(io.open('data/tmp/interp5c/c_layer.json', encoding='utf-8'))
D = json.load(io.open('data/tmp/interp5c/d_layer.json', encoding='utf-8'))
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))

NAMES = ['清凝', '老君', '玄离', '无限', '明王', '郑夫人', '顾婕', '罗小白', '王元生', '真人']
print('=== C 层各页画面描述/事件里出现的角色名 ===')
for pk, pv in C.items():
    blob = ' '.join(str(pv.get(k, '')) for k in ('place', 'time'))
    for p in pv.get('people') or []:
        blob += ' ' + str(p.get('action', '')) + ' ' + str(p.get('emotion', ''))
    for e in pv.get('events') or []:
        blob += ' ' + json.dumps(e, ensure_ascii=False)
    hit = sorted({n for n in NAMES if n in blob})
    print('  p%-4s %s' % (pk, '、'.join(hit) or '—'))

print('\n=== 真值表里这五页的权威条目 ===')
for person, v in T['person'].items():
    for e in v['entries']:
        f = e.get('file', '')
        for pg in ('0048', '0236', '0718', '0875', '0957'):
            if f.startswith('chars/temp/heads_v4/%s_' % pg):
                print('  %-6s %s' % (person, f.split('/')[-1]))

print('\n=== D 层身份判定 vs 真值表直查 ===')
truth = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
for r in D:
    if not r.get('identity'):
        continue
    hf = r.get('head_match')
    t = truth.get(hf)
    flag = '✅一致' if t == r['identity'] else ('⚠️冲突' if t else 'ℹ️真值表无此头')
    print('  p%-4d %-4s D=%-4s 头=%-14s 真值表=%-6s %s  来源=%s'
          % (r['page'], r['ref'], r['identity'], (hf or '').split('/')[-1], t or '—', flag,
             r.get('identity_src')))
