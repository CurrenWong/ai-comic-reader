# -*- coding: utf-8 -*-
"""发布前一致性体检：真值表新旧、硬编码路径、README 里的死引用、目录卫生。"""
import io
import json
import os
import re
import subprocess

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

print('=== 1. 真值表：权威 vs 已渲染交付物 ===')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
tot = 0
for p, v in T['person'].items():
    n = len(v.get('entries') or [])
    pages = len({e.get('page') for e in (v.get('entries') or [])})
    tot += n
    print('  %-8s 头图 %3d 条，覆盖 %3d 页' % (p, n, pages))
print('  权威合计 %d 条' % tot)
md = io.open('chars/真值表.md', encoding='utf-8').read()
head = md.splitlines()[3:6]
print('  已渲染 chars/真值表.md 头部：%s' % ' '.join(head)[:150])
stale = ('193' in md and tot != 193)
print('  → 已渲染交付物%s' % ('过期（写的是 193）' if stale else '与权威一致'))

print('\n=== 2. tools/ 里的硬编码绝对路径（公开仓库会失效）===')
hits = []
for d in ['tools/util', 'tools/pipeline']:
    for f in sorted(os.listdir(d)):
        if not f.endswith('.py'):
            continue
        p = os.path.join(d, f)
        t = io.open(p, encoding='utf-8', errors='replace').read()
        for m in re.finditer(r'[A-Za-z]:[\\/][^"\'\n]{4,60}', t):
            hits.append((d + '/' + f, m.group(0)[:60]))
print('  %d 处' % len(hits))
for h in hits:
    print('   %-34s %s' % h)

print('\n=== 3. README/文档里的死引用 ===')
files = subprocess.run(['git', 'ls-files', '-z'], capture_output=True).stdout
tracked = [f.decode('utf-8', 'replace') for f in files.split(b'\0') if f]
mds = [f for f in tracked if f.endswith('.md')]
dead = []
for f in mds:
    t = io.open(f, encoding='utf-8', errors='replace').read()
    for m in re.finditer(r'\[[^\]]*\]\(([^)#][^)]*)\)', t):
        link = m.group(1).strip()
        if link.startswith(('http://', 'https://', 'mailto:')):
            continue
        base = os.path.dirname(f)
        cand = os.path.normpath(os.path.join(base, link.split('#')[0]))
        if not os.path.exists(cand):
            dead.append((f, link))
print('  死引用 %d 处' % len(dead))
for d in dead[:20]:
    print('   %-28s → %s' % d)

print('\n=== 4. 目录卫生 ===')
for f in sorted(os.listdir('.')):
    if f in ('.git',):
        continue
    if os.path.isfile(f):
        print('  %-30s %d B' % (f, os.path.getsize(f)))
print('\n  大目录（未跟踪，不该进仓库）：')
for d in ['_trash', 'data/tmp', 'chars/temp', 'pages', 'src']:
    if os.path.isdir(d):
        tot = sum(os.path.getsize(os.path.join(dp, x))
                  for dp, _, fs in os.walk(d) for x in fs)
        print('   %-12s %7.1f MB  跟踪: %s'
              % (d, tot / 1048576,
                 '是' if any(f.startswith(d + '/') for f in tracked) else '否'))
