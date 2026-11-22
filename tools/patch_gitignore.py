# -*- coding: utf-8 -*-
"""给 .gitignore 补齐图片与临时目录。"""
import io

p = '.gitignore'
s = io.open(p, encoding='utf-8').read()
add = """
# 人物图像与拼图（体积大，按需本地保留）
chars/*.jpg
chars/heads/
chars/gallery/
chars/refs/
data/tmp/
data/_superseded/*.jsonl

# 一次性脚本的中间产物
tools/__pycache__/
"""
if 'chars/heads/' not in s:
    s += add
io.open(p, 'w', encoding='utf-8').write(s)
print('gitignore updated')
