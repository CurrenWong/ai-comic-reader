# -*- coding: utf-8 -*-
"""把逐话梗概的 5 页 PNG 打包成 zip（便于一次发送）。"""
import glob
import os
import zipfile

os.chdir(r'D:\Project\AI_comic_reader')
ps = sorted(glob.glob('docs/png/逐话梗概_p*.png'))
z = 'docs/png/逐话梗概_全5页.zip'
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for p in ps:
        f.write(p, os.path.basename(p))
print('zip: %s  %d KB  (%d 张)' % (z, os.path.getsize(z) // 1024, len(ps)))
for p in ps + ['docs/png/故事主线.png']:
    print('  %-34s %d KB' % (os.path.basename(p), os.path.getsize(p) // 1024))
