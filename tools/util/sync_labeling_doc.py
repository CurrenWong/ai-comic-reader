# -*- coding: utf-8 -*-
"""把 name_clues.py 里的 DOC 字符串原样写出到 docs/角色标注流程.md（保证两处不漂移）。
不运行 name_clues 主逻辑，因此不会重建 chars/名字线索/。"""
import ast
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
src = io.open('tools/util/name_clues.py', encoding='utf-8').read()

# 取出 DOC = """...""" 的字面量
m = re.search(r'DOC\s*=\s*("""|\'\'\')(.*?)\1', src, re.S)
if not m:
    raise SystemExit('没找到 DOC 字面量，检查 name_clues.py')
doc = m.group(2)
if doc.startswith('\n'):
    doc = doc[1:]

# 头部加一行来源说明（若还没有）
head = ('# 角色标注方法（当前可用流程）\n\n'
        '> 本文件由 `tools/util/name_clues.py` 里的 `DOC` 生成（改内容请改脚本，'
        '再跑 `tools/util/sync_labeling_doc.py`）。\n')
doc = re.sub(r'^# 角色标注方法（当前可用流程）\s*\n', head, doc, count=1)

io.open('docs/角色标注流程.md', 'w', encoding='utf-8').write(doc)
print('-> docs/角色标注流程.md 已从脚本 DOC 同步（%d 字）' % len(doc))
for kw in ['_trash/2026-11-25', '当前 5 人', 'panel_match.py', '未生成']:
    print('   含「%s」：%s' % (kw, kw in doc))
