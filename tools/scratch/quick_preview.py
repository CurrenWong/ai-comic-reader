# -*- coding: utf-8 -*-
import os

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
im = Image.open('chars/真值表.png').convert('RGB')
print('原图', im.size, os.path.getsize('chars/真值表.png') // 1024, 'KB')
im2 = im.copy()
im2.thumbnail((1300, 6000))
im2.save('chars/新角色/真值表_193条_预览.jpg', quality=88, optimize=True)
print('预览', im2.size,
      os.path.getsize('chars/新角色/真值表_193条_预览.jpg') // 1024, 'KB')
