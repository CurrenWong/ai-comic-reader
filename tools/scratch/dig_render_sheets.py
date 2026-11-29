# -*- coding: utf-8 -*-
"""读 render_sheets.py，搞清「解读框版」的版式（画面区怎么算高度、台本文字从哪开始）。"""
import io
import os
import re

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
t = io.open('tools/interp/render_sheets.py', encoding='utf-8').read()
print('共 %d 字符 / %d 行' % (len(t), t.count('\n')))

# 找所有函数定义与关键版式常量
print('\n=== 函数 ===')
for m in re.finditer(r'^def (\w+)\(.*?\):', t, re.M):
    print('   %s' % m.group(0))

print('\n=== 关键版式/拼接片段 ===')
for i, ln in enumerate(t.splitlines()):
    if re.search(r'(解读框版|框版|new\(|paste|canvas|height|H\s*=|台本|逐格|text_y|font|crop|bbox|draw)', ln):
        print('%4d| %s' % (i + 1, ln.rstrip()[:130]))
