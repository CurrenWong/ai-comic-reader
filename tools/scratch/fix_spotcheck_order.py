# -*- coding: utf-8 -*-
"""把 THR 计算块移到 rows/tidx 定义之后（脚本内顺序修正）。"""
import io

p = r'D:\Project\AI_comic_reader\tools\util\spotcheck_direct.py'
s = io.open(p, encoding='utf-8').read()
start = s.find('THR = {}')
end = s.find("OUT = 'chars/直给区抽查'")
assert start > 0 and end > start
block = s[start:end]
s = s[:start] + s[end:]
anchor = 'tidx = {t: i for i, t in enumerate(tag_ids)}'
assert anchor in s
s = s.replace(anchor, anchor + '\n\n' + block.rstrip() + '\n', 1)
io.open(p, 'w', encoding='utf-8').write(s)
print('moved THR block after tidx')
