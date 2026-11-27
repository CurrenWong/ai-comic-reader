# -*- coding: utf-8 -*-
"""造一个 2KB 小图，用于测试外发配额是否为绝对封禁（不是体积门槛）。"""
import os

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
p = 'data/tmp/_quota_probe.png'
Image.new('RGB', (64, 64), (30, 90, 170)).save(p)
print('%s %d 字节' % (p, os.path.getsize(p)))
