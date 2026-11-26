# -*- coding: utf-8 -*-
"""把 AGENTS.md 里被重复插入 6 次的「切头定义」段去重，只保留一份（放在「唯一真值表」之前）。"""
import io

p = 'AGENTS.md'
s = io.open(p, encoding='utf-8').read()
MARK = '## 切头（heads_v4）的正确定义'
NEXT = '## 唯一真值表'

# 1) 取出第一份块（含内容，不含后续标题）
i = s.index(MARK)
j = s.find('\n## ', i + 1)
block = s[i:j + 1]

# 2) 删掉所有该块
out, n = s, 0
while MARK in out:
    a = out.index(MARK)
    b = out.find('\n## ', a + 1)
    out = out[:a] + (out[b + 1:] if b != -1 else '')
    n += 1

# 3) 在「唯一真值表」之前插回一份
k = out.index(NEXT)
out = out[:k] + block + '\n' + out[k:]
io.open(p, 'w', encoding='utf-8').write(out)
print('删掉重复 %d 份，现有 %d 份' % (n - 1, out.count(MARK)))
print('二级标题：')
for i2, l in enumerate(out.splitlines(), 1):
    if l.startswith('## '):
        print('  %3d %s' % (i2, l))
