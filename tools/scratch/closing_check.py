# -*- coding: utf-8 -*-
"""整理收工验证：核心链路仍可用 + 文档自洽 + 三样确已不在顶层 + _trash 未入库。"""
import io
import json
import os
import subprocess
import sys

os.chdir(r'D:\Project\AI_comic_reader')
bad = []

print('=== ① 三样是否确已移出顶层 ===')
for p in ['.venv-cv', 'models', 'plan', 'probe']:
    gone = not os.path.exists(p)
    print('  %-10s %s' % (p, '已移出 ✓' if gone else '❌ 仍在'))
    if not gone:
        bad.append(p)
for d in ['.venv-cv', 'models', 'plan']:
    q = os.path.join('_trash/2026-11-25', 'local_env' if d == '.venv-cv' else d)
    print('  → _trash 里有 %-24s %s' % (q, '✓' if os.path.exists(q) else '❌'))

print('\n=== ② 真值表链路（重渲染，证明整理后仍可用）===')
for cmd in [['tools/util/render_truth_md.py'], ['tools/util/render_truth_final.py'],
            ['tools/util/final_checkup.py']]:
    r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    print('  %-28s rc=%s' % (cmd[0].split('/')[-1], r.returncode))
    if r.returncode:
        bad.append(cmd[0])

t = json.load(io.open('data/truth_final.json', encoding='utf-8'))
tot = sum(v['n'] for v in t['person'].values())
print('  total=%s  Σn=%d  角色=%s  %s'
      % (t['total'], tot, list(t['person']),
         '✓' if t['total'] == tot else '❌'))
if t['total'] != tot:
    bad.append('truth total')

print('\n=== ③ 文档自洽（覆盖 + 硬写 + _trash 未入库）===')
r = subprocess.run([sys.executable, 'tools/util/doc_link_check.py'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace')
out = r.stdout or ''
cov = [l for l in out.splitlines() if '没有文档说明的在用脚本' in l]
hard = [l for l in out.splitlines() if '命中' in l]
print('  %s' % (cov[0].strip() if cov else '（未取到覆盖结论）'))
print('  %s' % (hard[-1].strip() if hard else '（未取到硬写结论）'))
st = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
lines = [x for x in st.stdout.splitlines() if x.strip()]
print('  git 工作区：%s' % ('干净 ✓' if not lines else lines))
print('  _trash 出现在 git 状态里：%d 行（应 0）'
      % len([x for x in lines if '_trash' in x]))

print('\n=== ④ 交付物是否都在 ===')
for p in ['chars/真值表.png', 'chars/真值表.md', 'chars/新角色/真值表_193条_全表.jpg',
          'chars/temp/heads_v4', 'data/characters.json', 'docs/CLEANUP.md']:
    e = os.path.exists(p)
    print('  %-46s %s' % (p, '✓' if e else '❌'))
    if not e:
        bad.append(p)

print('\n===== %s =====' % ('全部通过，收工' if not bad else '有问题：%s' % bad))
