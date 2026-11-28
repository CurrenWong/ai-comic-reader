# -*- coding: utf-8 -*-
"""校验新建 skill 的结构：文件清单、frontmatter、描述长度与触发词。"""
import io
import os
import re

d = r'C:\Users\curre\.copaw\workspaces\J6c4mu\skills\send-files-tmpfile'
print('skill 目录:', d)
for dp, _, fs in os.walk(d):
    for f in fs:
        p = os.path.join(dp, f)
        print('   %-22s %6d B' % (os.path.relpath(p, d), os.path.getsize(p)))
t = io.open(os.path.join(d, 'SKILL.md'), encoding='utf-8').read()
fm = t.split('---')[1]
name = re.search(r'^name:\s*(.+)$', fm, re.M).group(1).strip()
desc = re.search(r'^description:\s*(.+)$', fm, re.M).group(1).strip().strip('"')
print('\nfrontmatter name =', name)
print('description 长度 = %d 字符（上限 200）' % len(desc))
words = ['发文件', '配额', '临时链接', 'tmpfile', '上传文件', '发zip', 'send_file_to_user',
         '发图', '下载链接']
print('触发词命中:', [w for w in words if w in desc])
print('正文长度 = %d 行 / %d 字符' % (len(t.splitlines()), len(t)))
