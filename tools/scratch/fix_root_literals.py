# -*- coding: utf-8 -*-
"""1) 撤回 tools/scratch 的路径改写（归档区不动）；2) 把 ROOT 字面量改成自推导。"""
import io
import os
import re
import subprocess

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
PY = r'C:\Users\curre\.conda\envs\copaw\python.exe'

r = subprocess.run(['git', 'checkout', '--', 'tools/scratch'], capture_output=True, text=True)
print('撤回 tools/scratch：rc=%s' % r.returncode)

LIT = re.compile(r"ROOT\s*=\s*r?[\"']D:[\\\\/]Project[\\\\/]AI_comic_reader[\"']")
DERIVE = ("ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))")
changed = []
for d in ['tools/util', 'tools/pipeline']:
    for f in sorted(os.listdir(d)):
        if not f.endswith('.py'):
            continue
        p = os.path.join(d, f)
        t = io.open(p, encoding='utf-8').read()
        if not LIT.search(t):
            continue
        new = LIT.sub(DERIVE, t)
        io.open(p, 'w', encoding='utf-8').write(new)
        changed.append(p)
print('ROOT 字面量改自推导：%d 个' % len(changed))
for c in changed:
    print('   ', c)

bad = []
for d in ['tools/util', 'tools/pipeline']:
    for f in sorted(os.listdir(d)):
        if f.endswith('.py'):
            p = os.path.join(d, f)
            rr = subprocess.run([PY, '-m', 'py_compile', p], capture_output=True, text=True)
            if rr.returncode != 0:
                bad.append((p, (rr.stderr or '').strip().splitlines()[-1]))
print('\n语法自检：失败 %d 个' % len(bad))
for b in bad:
    print('   ', b)

print('\n剩余硬编码（D: 项目根 / 用户目录）：')
hits = []
for d in ['tools/util', 'tools/pipeline']:
    for f in sorted(os.listdir(d)):
        if not f.endswith('.py'):
            continue
        p = os.path.join(d, f)
        t = io.open(p, encoding='utf-8', errors='replace').read()
        for m in re.finditer(r"[A-Za-z]:[\\/][^\"'\n]{4,60}", t):
            s = m.group(0)
            if 'AI_comic_reader' in s or 'curre' in s:
                hits.append((d + '/' + f, s[:60]))
print('  %d 处' % len(hits))
for h in hits:
    print('   %-32s %s' % h)
