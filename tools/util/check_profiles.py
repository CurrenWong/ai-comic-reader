# -*- coding: utf-8 -*-
"""校验 人物档案.md 里引用的图片是否都存在。"""
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

s = io.open('chars/人物档案.md', encoding='utf-8').read()
refs = re.findall(r'!\[[^\]]*\]\(([^)]+)\)', s)
bad = [r for r in refs if not os.path.exists(r)]
print('图片引用 %d 条，缺失 %d 条' % (len(refs), len(bad)))
for b in bad[:8]:
    print('  缺失：', b)
