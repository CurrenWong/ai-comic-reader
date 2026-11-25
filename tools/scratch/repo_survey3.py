# -*- coding: utf-8 -*-
"""盘点第三轮：判断 models/、plan/、probe/ 是否还在用；看文档相关上下文。"""
import io
import os
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')

print('=== 谁引用 models/ 或 head_v20s ===')
r = subprocess.run(['git', 'grep', '-l', '-e', 'head_v20s', '-e', 'models/',
                    '--', '*.py', '*.md'],
                   capture_output=True, text=True, errors='replace')
print('  git grep 命中：%s' % (r.stdout.splitlines() or '无'))

print('\n=== plan/ 的内容 ===')
for p in sorted(os.listdir('plan')):
    f = os.path.join('plan', p)
    print('  %-34s %s' % (p, '目录' if os.path.isdir(f) else
                          '%.2f MB' % (os.path.getsize(f) / 1048576)))
r = subprocess.run(['git', 'ls-files', 'plan'], capture_output=True, text=True)
print('  跟踪：%s' % r.stdout.splitlines())
for p in ['plan/fix1.py', 'plan/fix2.py']:
    if os.path.exists(p):
        print('  --- %s 前 300 字 ---' % p)
        print('     ' + io.open(p, encoding='utf-8',
                                errors='replace').read()[:300].replace('\n', ' | '))

print('\n=== probe/ 的内容 ===')
for p in sorted(os.listdir('probe')):
    print('  %s' % p)
r = subprocess.run(['git', 'ls-files', 'probe'], capture_output=True, text=True)
print('  跟踪：%s' % r.stdout.splitlines())

print('\n=== AGENTS.md 里 头图聚类 / 头图分族统计 的上下文 ===')
s = io.open('AGENTS.md', encoding='utf-8').read()
for kw in ['头图聚类', '头图分族统计', 'chars/img', 'chars/png']:
    i = s.find(kw)
    if i >= 0:
        print('  [%s] …%s…' % (kw, s[max(0, i - 120):i + 160].replace('\n', ' ')))

print('\n=== docs/REPO.md 全文（看现状）===')
print(io.open('docs/REPO.md', encoding='utf-8').read())
