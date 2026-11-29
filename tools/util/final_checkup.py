# -*- coding: utf-8 -*-
"""收尾体检：① 语法 ② 真值表完整性 ③ 重渲染并复现表头文字 ④ 交叉引用的旧计数"""
import glob
import io
import json
import os
import py_compile
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

print('=== ① 语法检查（改动过的脚本）===')
for p in ['tools/util/make_truth_final.py', 'tools/util/render_truth_md.py',
          'tools/util/render_truth_final.py', 'tools/util/verify_siglip.py',
          'tools/scratch/cluster_stats.py']:
    try:
        py_compile.compile(p, doraise=True)
        print('  ok   %s' % p)
    except Exception as e:
        print('  FAIL %s -> %s' % (p, e))

print('\n=== ② 真值表完整性 ===')
t = json.load(io.open('data/truth_final.json', encoding='utf-8'))
tot_n = sum(v['n'] for v in t['person'].values())
tot_f = sum(len(v['files']) for v in t['person'].values())
print('  person 键顺序 %s' % list(t['person'].keys()))
print('  声明 total=%d ｜ Σn=%d ｜ Σfiles=%d' % (t['total'], tot_n, tot_f))
ok = t['total'] == tot_n == tot_f
print('  一致：%s' % ('✅' if ok else '❌'))
seen = {}
dups = []
for p, v in t['person'].items():
    print('  %-4s n=%-3d pages=%-3d entries=%-3d 文件存在=%s'
          % (p, v['n'], v['page_count'], len(v.get('entries', [])),
             all(os.path.exists(f) for f in v['files'])))
    for f in v['files']:
        if f in seen:
            dups.append((f, seen[f], p))
        seen[f] = p
print('  跨人物重复文件：%d %s' % (len(dups), dups[:5]))
print('  entries/page 与 files 对齐：%s'
      % all(len(v.get('entries', [])) == len(v['files']) for v in t['person'].values()))

print('\n=== ③ 重渲染 ===')
for p in ['tools/util/render_truth_md.py', 'tools/util/render_truth_final.py']:
    r = subprocess.run([sys.executable, p], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    print('  %s rc=%s %s' % (os.path.basename(p), r.returncode,
                             (r.stdout or '').strip()[-120:]))
cap = (' · '.join('%s %d' % (p, t['person'][p]['n']) for p in t['person'])
       + ' ＝ 共 %d 条 ｜ %s' % (t['total'], t['built']))
print('  表头文字应为：%s' % cap)
for f in ['chars/真值表.md', 'chars/真值表.png']:
    print('  %s  %d KB  mtime=%s' % (f, os.path.getsize(f) // 1024,
                                     os.path.getmtime(f)))

print('\n=== ④ 交叉引用里的旧计数（163 / 48 / 118）===')
pats = ['163 条', '＝ 163', '48 条', '118 条', '清凝10 / 老君10']
for p in ['AGENTS.md', 'docs/REPO.md', 'docs/FINDINGS.md', 'MEMORY.md']:
    if not os.path.exists(p):
        continue
    s = io.open(p, encoding='utf-8').read()
    hits = [x for x in pats if x in s]
    print('  %-18s %s' % (p, hits or '无'))
