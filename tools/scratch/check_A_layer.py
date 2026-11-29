# -*- coding: utf-8 -*-
"""查 A 层的定义 + 五页产物在公开仓库里是否存在。"""
import os
import re
import subprocess

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

print('=== docs/解读流水线.md ===')
print(open('docs/解读流水线.md', encoding='utf-8').read())

print('\n=== 仓库里提到 "A 层 / A层" 的地方 ===')
for dp, dn, fn in os.walk('.'):
    dn[:] = [x for x in dn if x not in ('.git', '_trash', '__pycache__', 'node_modules')]
    for f in fn:
        if not f.endswith(('.md', '.py', '.json', '.txt')):
            continue
        p = os.path.join(dp, f)
        try:
            t = open(p, encoding='utf-8', errors='replace').read()
        except Exception:
            continue
        for m in re.finditer(r'.{0,60}A\s*层.{0,80}', t):
            print('  %-46s %s' % (os.path.relpath(p, '.').replace('\\', '/'),
                                  m.group(0).replace('\n', ' ')[:150]))

print('\n=== interp5c 产物是否在 git 里 ===')
r = subprocess.run(['git', 'ls-files', 'data/tmp'], capture_output=True, text=True)
tracked = [x for x in r.stdout.splitlines() if x.strip()]
print('  data/tmp 下被跟踪的文件数：%d' % len(tracked))
for x in tracked[:20]:
    print('     ', x)

print('\n=== 五页相关文档是否在 git 里 ===')
for f in ['docs/五页解读流程测试_完整重跑.md', 'docs/P0试点报告_5页.md', 'docs/PIPELINE.md',
          'docs/当前状态.md', 'docs/FINDINGS.md', 'docs/角色标注流程.md']:
    r = subprocess.run(['git', 'ls-files', '--error-unmatch', f], capture_output=True, text=True)
    print('  %-44s %s' % (f, '在仓库 ✓' if r.returncode == 0 else '不在仓库 ✗'))

print('\n=== 远端仓库 URL ===')
r = subprocess.run(['git', 'remote', '-v'], capture_output=True, text=True)
print(' ', r.stdout.strip())
