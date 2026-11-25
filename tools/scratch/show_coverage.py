# -*- coding: utf-8 -*-
"""只打印 doc_link_check 的"覆盖检查"与"硬写检查"两节的结论行。"""
import io
import subprocess
import sys

r = subprocess.run([sys.executable, 'tools/util/doc_link_check.py'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace')
lines = (r.stdout or '').splitlines()
keep = False
for l in lines:
    if '文档覆盖检查' in l or '真值表数字' in l:
        keep = True
    elif '特别检查' in l:
        keep = False
    if keep:
        print(l)
print('---')
print('\n'.join(l for l in lines if '未被 docs/REPO.md 提到' in l or '命中' in l))
