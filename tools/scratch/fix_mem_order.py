# -*- coding: utf-8 -*-
"""把追加在文件尾的笔记块移到 <!-- notes:auto --> 之前（符合该日记格式约定）。"""
import io

p = r'C:\Users\curre\.copaw\workspaces\J6c4mu\memory\2026-11-28.md'
t = io.open(p, encoding='utf-8').read()
MARK = '<!-- notes:auto -->'
END = '<!-- /notes:auto -->'
start = t.find('**五页（48/236/718/875/957）完整解读已产出并投递**')
if start < 0:
    print('未找到笔记块，无需调整')
    raise SystemExit
block = t[start:].rstrip() + '\n'
head = t[:start].rstrip()
# 去掉尾部多余的 <!-- /notes --> 标记（若有）
for tag in ('<!-- /notes -->', END):
    head = head.replace(tag, '').rstrip()
new = head + '\n\n' + block + '\n' + END + '\n'
io.open(p, 'w', encoding='utf-8').write(new)
print('已调整：笔记块移到 notes:auto 之前（%d 字符）' % len(block))
