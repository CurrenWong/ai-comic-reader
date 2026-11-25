# -*- coding: utf-8 -*-
"""仓库盘点：目录占用 / 文件数 / 是否被文档引用 / git 跟踪状态。"""
import glob
import io
import os
import re
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')


def size_of(p):
    if os.path.isfile(p):
        return os.path.getsize(p)
    t = 0
    for r, _, fs in os.walk(p):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(r, f))
            except Exception:
                pass
    return t


def mb(n):
    return '%.1f MB' % (n / 1048576)


print('=== 顶层 ===')
for e in sorted(os.listdir('.')):
    if e in ('.git',):
        continue
    p = os.path.join('.', e)
    n = len(glob.glob(p + '/**/*', recursive=True)) if os.path.isdir(p) else 1
    print('  %-16s %-9s %s' % (e, mb(size_of(p)), '目录' if os.path.isdir(p) else ''))

print('\n=== chars/ ===')
for e in sorted(os.listdir('chars')):
    p = os.path.join('chars', e)
    n = len(glob.glob(p + '/**/*', recursive=True)) if os.path.isdir(p) else 1
    print('  %-20s %-9s %d 项' % (e, mb(size_of(p)), n))

print('\n=== chars/新角色 明细 ===')
for e in sorted(os.listdir('chars/新角色')):
    p = os.path.join('chars/新角色', e)
    import time
    print('  %-46s %-8s %s' % (e, mb(size_of(p)),
                               time.strftime('%Y-%m-%d %H:%M',
                                             time.localtime(os.path.getmtime(p)))))

print('\n=== chars/img、chars/refs、chars/temp ===')
for d in ['chars/img', 'chars/refs', 'chars/temp']:
    if os.path.isdir(d):
        fs = sorted(os.listdir(d))
        print('  %-14s %d 项 %s  %s' % (d, len(fs), mb(size_of(d)), fs[:8]))

print('\n=== data/ ===')
for e in sorted(os.listdir('data')):
    p = os.path.join('data', e)
    n = len(glob.glob(p + '/**/*', recursive=True)) if os.path.isdir(p) else 1
    print('  %-20s %-9s %d 项' % (e, mb(size_of(p)), n))

print('\n=== data/tmp ===')
print('  %d 项 %s' % (len(os.listdir('data/tmp')), mb(size_of('data/tmp'))))
for e in sorted(os.listdir('data/tmp')):
    print('    %-44s %-8s' % (e, mb(size_of(os.path.join('data/tmp', e)))))

print('\n=== 文档引用检查 ===')
docs = {}
for p in ['AGENTS.md', 'docs/REPO.md', 'docs/FINDINGS.md',
          'tools/scratch/README.md', 'MEMORY.md']:
    if os.path.exists(p):
        docs[p] = io.open(p, encoding='utf-8').read()
allt = '\n'.join(docs.values())

print('\ntools/util/ 共 %d 个脚本，其中未被任何文档提到的：'
      % len(glob.glob('tools/util/*.py')))
un = []
for p in sorted(glob.glob('tools/util/*.py')):
    if os.path.basename(p) not in allt:
        un.append(os.path.basename(p))
for i in range(0, len(un), 4):
    print('    ' + '  '.join('%-30s' % x for x in un[i:i + 4]))
print('  未被提到共 %d 个' % len(un))

print('\n=== git 状态 ===')
r = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
print('  改动 %d 行' % len([x for x in r.stdout.splitlines() if x.strip()]))
r2 = subprocess.run(['git', 'ls-files'], capture_output=True, text=True)
tf = r2.stdout.splitlines()
print('  已跟踪文件 %d 个' % len(tf))
top = {}
for f in tf:
    k = f.split('/')[0] if '/' in f else f
    top[k] = top.get(k, 0) + 1
print('  按顶层：%s' % sorted(top.items(), key=lambda x: -x[1]))
print('\n  _trash 是否存在：%s  %s'
      % (os.path.exists('_trash'), mb(size_of('_trash')) if os.path.exists('_trash') else ''))
gi = io.open('.gitignore', encoding='utf-8').read() if os.path.exists('.gitignore') else ''
print('  .gitignore 含 _trash：%s' % ('_trash' in gi))
