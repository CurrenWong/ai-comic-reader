# -*- coding: utf-8 -*-
"""列出角色标签里可能的本作角色，并准备装 timm。"""
import csv
import io
import subprocess
import sys

p = r'D:\Project\AI_comic_reader\data\tmp\selected_tags.csv'
rows = list(csv.reader(io.open(p, encoding='utf-8')))[1:]
chars = [(r[0], r[1], int(r[3])) for r in rows if r[2] == '4']
print('角色标签 %d 个，前 15 个示例:' % len(chars))
for c in chars[:15]:
    print('   ', c)

KW = ['xiao', 'wuxian', 'wu_xian', 'huangshou', 'huang_shou', 'nezha', 'yao',
      'ren_', 'luo', 'xiaogui', 'xiaohei', 'qianxue', 'hanfu', 'fox', 'cat',
      'cheng', 'ling', 'qing', 'wu_', 'lao', 'xuan', 'tai', 'ming', 'bai']
hit = [c for c in chars if any(k in c[1].lower() for k in KW)]
print('\n关键词命中 %d 个角色标签:' % len(hit))
for c in hit[:80]:
    print('   %-38s %d' % (c[1], c[2]))

print('\n--- 装 timm ---')
r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'timm'],
                   capture_output=True, text=True, timeout=900)
print('rc=', r.returncode, (r.stdout or '')[-400:], (r.stderr or '')[-400:])
