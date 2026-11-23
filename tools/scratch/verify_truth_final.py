# -*- coding: utf-8 -*-
"""校验唯一真值表：文件存在、页码一致、可读版齐全、旧表无残留引用。"""
import io
import json
import os
import re
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')

final = json.load(open('data/truth_final.json', encoding='utf-8'))
page_of, desc_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        page_of[h['file']] = int(r['page'])
        desc_of[h['file']] = h.get('desc') or ''

ok = True
print('=== 1. 文件存在性 ===')
for p, d in final['person'].items():
    miss = [f for f in d['files'] if not os.path.exists(f)]
    if miss:
        ok = False
    print('  %-4s %2d 张，缺文件 %d %s' % (p, len(d['files']), len(miss),
                                          miss[:3] if miss else ''))

print('\n=== 2. 页码一致性 ===')
bad = 0
for p, d in final['person'].items():
    for e in d['entries']:
        if e['page'] is None:
            continue
        real = page_of.get(e['file'])
        if real is None or real != e['page']:
            bad += 1
            print('  ✗ %s 表内 p%s，实际 %s' % (e['file'], e['page'], real))
print('  页码不一致 %d 条' % bad)
ok = ok and bad == 0

print('\n=== 3. 可读版完整性 ===')
md = io.open('chars/真值表.md', encoding='utf-8').read()
n_md = len(re.findall(r'\| `chars/|`data/refs/', md))
print('  chars/真值表.md 列出 %d 行（应为 34）' % n_md)
ok = ok and n_md == final['total']

print('\n=== 4. 旧表无残留引用（tools/pipeline、tools/util、docs） ===')
hits = []
for root, _, fs in os.walk('tools'):
    if 'scratch' in root:
        continue
    for f in fs:
        if not f.endswith('.py'):
            continue
        p = os.path.join(root, f)
        s = io.open(p, encoding='utf-8', errors='ignore').read()
        for pat in ('truth_v2', 'truth_v3', 'truth_seeds', 'names_k_files', 'names_k.json'):
            if pat in s:
                hits.append('%s → %s' % (p, pat))
for f in ('docs/REPO.md', 'docs/PIPELINE.md', 'docs/FINDINGS.md', 'AGENTS.md'):
    s = io.open(f, encoding='utf-8', errors='ignore').read()
    for pat in ('truth_v2', 'truth_v3', 'truth_seeds'):
        if pat in s:
            hits.append('%s → %s（文档提及，需确认是历史说明）' % (f, pat))
if hits:
    for h in hits:
        print('  · %s' % h)
else:
    print('  无残留引用')

print('\n=== 5. git 状态 ===')
st = subprocess.run(['git', 'status', '--short'], capture_output=True, text=True)
print('  ' + (st.stdout.strip() or '干净'))
ok = ok and not st.stdout.strip()

print('\n结论：%s' % ('全部通过 ✓' if ok else '有问题，见上 ✗'))
