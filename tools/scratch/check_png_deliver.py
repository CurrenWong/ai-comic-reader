# -*- coding: utf-8 -*-
"""交付物终检：两张渲染 PNG + zip 的完整性与仓库状态。"""
import glob
import os
import subprocess
import zipfile

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
bad = []
print('=== 渲染产物 ===')
for p in ['docs/png/故事主线.png'] + sorted(glob.glob('docs/png/逐话梗概_p*.png')):
    try:
        im = Image.open(p)
        im.verify()
        im = Image.open(p)
        ok = im.size[0] > 1000
        print('  %-30s %s  %6d KB  %s' % (os.path.basename(p), str(im.size),
              os.path.getsize(p) // 1024, '✓' if ok else '❌'))
        if not ok:
            bad.append(p)
    except Exception as e:
        print('  %-30s ❌ %s' % (os.path.basename(p), e))
        bad.append(p)

z = 'docs/png/逐话梗概_全5页.zip'
with zipfile.ZipFile(z) as f:
    names = f.namelist()
    assert all(f.testzip() is None for _ in [0])
print('  %-30s %6d KB  %d 张  %s' % (os.path.basename(z),
      os.path.getsize(z) // 1024, len(names), '✓' if len(names) == 5 else '❌'))
if len(names) != 5:
    bad.append(z)

print('\n=== 源文件（可再生产物）===')
for p in ['docs/故事主线.md', 'docs/逐话梗概.md']:
    e = os.path.exists(p)
    print('  %-30s %s' % (p, '✓ %d 行' % len(open(p, encoding='utf-8').read().splitlines())
                          if e else '❌'))
    if not e:
        bad.append(p)

st = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True)
lines = [x for x in st.stdout.splitlines() if x.strip()]
print('\n=== git ===\n  工作区：%s' % ('干净 ✓' if not lines else lines))
if lines:
    bad.append('git dirty')
lg = subprocess.run(['git', 'log', '--oneline', '-3'], capture_output=True, text=True)
print('  最近提交：\n%s' % lg.stdout.strip())

print('\n===== %s =====' % ('交付物齐备' if not bad else '有问题：%s' % bad))
