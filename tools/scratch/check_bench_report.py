# -*- coding: utf-8 -*-
"""报告自检：SVG/表格数量、关键数字、是否有未替换的占位符。"""
import io
import re

h = io.open('docs/人物判别方法对比.html', encoding='utf-8').read()
print('字节 %d ｜ <svg> %d ｜ <table> %d ｜ <text> %d ｜ <rect> %d'
      % (len(h), h.count('<svg'), h.count('<table'), h.count('<text'), h.count('<rect')))
for k in ['0.932', '0.970', '0.976', '0.849', '0.949', '0.850', '0.920', '0.906', '0.947']:
    assert k in h, k
print('关键数字全部在位 ✓')
bad = re.findall(r'\{[a-z_]+\}', h)
print('未替换占位符：%s' % (bad or '无 ✓'))
print('章节：%s' % re.findall(r'<h2>(.*?)</h2>', h))
