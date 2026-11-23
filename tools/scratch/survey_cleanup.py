# -*- coding: utf-8 -*-
"""摸底：头图目录、data/tmp 体积、chars 下的 HTML、tools 下的脚本。"""
import os

os.chdir(r'D:\Project\AI_comic_reader')


def size(p):
    t = 0
    for root, _, fs in os.walk(p):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(root, f))
            except Exception:
                pass
    return t


def mb(n):
    return '%.1f MB' % (n / 1024 / 1024)


print('=== 头图目录 ===')
for d in ['chars/heads', 'chars/temp/heads_new', 'chars/temp/heads_pB',
          'chars/temp/heads_v2', 'chars/temp/heads_v3', 'chars/temp/heads_v4',
          'chars/gallery', 'pB', 'heads']:
    if os.path.isdir(d):
        n = len([f for f in os.listdir(d) if f.endswith(('.jpg', '.png'))])
        print('  %-26s %5d 张  %s' % (d, n, mb(size(d))))

print('\n=== chars/temp 下的目录 ===')
tp = 'chars/temp'
if os.path.isdir(tp):
    for d in sorted(os.listdir(tp)):
        p = os.path.join(tp, d)
        if os.path.isdir(p):
            n = len(os.listdir(p))
            print('  %-26s %5d 项  %s' % (d, n, mb(size(p))))

print('\n=== chars 下的 HTML ===')
for f in sorted(os.listdir('chars')):
    if f.endswith('.html'):
        print('  %-30s %s' % (f, mb(os.path.getsize('chars/' + f))))

print('\n=== data/tmp ===')
tot = size('data/tmp')
files = sorted(os.listdir('data/tmp'))
print('  共 %d 项，%s' % (len(files), mb(tot)))
big = sorted(((os.path.getsize(os.path.join('data/tmp', f)), f) for f in files
              if os.path.isfile(os.path.join('data/tmp', f))), reverse=True)[:12]
for s, f in big:
    print('    %-34s %s' % (f, mb(s)))

print('\n=== data/tmp 下的目录 ===')
for d in sorted(os.listdir('data/tmp')):
    p = os.path.join('data/tmp', d)
    if os.path.isdir(p):
        print('  %-26s %5d 项  %s' % (d, len(os.listdir(p)), mb(size(p))))

print('\n=== 仓库总体积 ===')
for d in ['chars', 'data', 'pages', 'tools', 'articles']:
    if os.path.isdir(d):
        print('  %-12s %s' % (d, mb(size(d))))

print('\n=== tools 脚本数 ===')
for d in ['tools/util', 'tools/scratch', 'tools/pipeline']:
    if os.path.isdir(d):
        print('  %-16s %d 个 .py' % (d, len([f for f in os.listdir(d) if f.endswith('.py')])))
