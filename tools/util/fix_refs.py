# -*- coding: utf-8 -*-
"""收尾：把 step11_rules 的引用改成 step11_rules，并检查所有 pipeline 引用是否有效。"""
import sys
import glob
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

TARGETS = (glob.glob(os.path.join(ROOT, 'tools', '**', '*.py'), recursive=True)
           + [os.path.join(ROOT, f) for f in ('README.md', 'AGENTS.md',
                                              'docs/REPO.md', 'docs/PIPELINE.md')])

n = 0
for p in TARGETS:
    if not os.path.exists(p):
        continue
    s = io.open(p, encoding='utf-8').read()
    o = s
    s = s.replace('step11_rules', 'step11_rules')
    if s != o:
        io.open(p, 'w', encoding='utf-8').write(s)
        n += 1
print('引用修正 %d 个文件' % n)

# 检查 run_all 里引用的脚本是否都存在
p = os.path.join(ROOT, 'tools', 'pipeline', 'run_all.py')
s = io.open(p, encoding='utf-8').read()
refs = re.findall(r"'((?:step\d\d_[a-z_]+)\.py)'", s)
print('run_all 引用：')
for r in refs:
    ok = os.path.exists(os.path.join(ROOT, 'tools', 'pipeline', r))
    print('   %-32s %s' % (r, 'OK' if ok else '缺失!'))
