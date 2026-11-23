# -*- coding: utf-8 -*-
"""最终校验：真值表交付物是否入库、仓库体积、目录状态。"""
import io
import json
import os
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')


def sh(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    return (r.stdout or '') + (r.stderr or '')


tracked = sh('git', 'ls-files').splitlines()
key = [f for f in tracked if '真值表' in f or 'truth_final' in f or 'wuxian' in f
       or f.endswith('AGENTS.md') or f.endswith('REPO.md')]
print('关键交付物是否入库：')
for f in ['chars/真值表.md', 'chars/真值表.png', 'data/truth_final.json',
          'data/refs/wuxian_L1.jpg', 'AGENTS.md', 'docs/REPO.md',
          'tools/util/verify_siglip.py']:
    print('  %-34s %s' % (f, '✓ 已跟踪' if f in tracked else '✗ 未跟踪'))

final = json.load(open('data/truth_final.json', encoding='utf-8'))
print('\n唯一真值表：%d 条' % final['total'])
for p in ['清凝', '老君', '无限', '玄离']:
    d = final['person'][p]
    print('  %-4s %2d 张 / %2d 页' % (p, d['n'], d['page_count']))
print('  未纳入（无 v4 对应）：%d' % len(final.get('dropped_no_v4') or []))


def sz(p):
    if os.path.isfile(p):
        return os.path.getsize(p)
    return sum(os.path.getsize(os.path.join(r, f))
               for r, _, fs in os.walk(p) for f in fs)


print('\n体积：')
for d in ['chars', 'data', 'pages', 'tools', '_trash']:
    print('  %-10s %7.1f MB' % (d, sz(d) / 1024 / 1024))
print('  git 对象 %s' % sh('git', 'count-objects', '-vH').strip().splitlines()[1])

print('\n目录：')
print('  chars/     %s' % sorted(os.listdir('chars')))
print('  data/tmp/  %d 项' % len(os.listdir('data/tmp')))
print('  tools/util %d 个 .py' % len([f for f in os.listdir('tools/util')
                                      if f.endswith('.py')]))
