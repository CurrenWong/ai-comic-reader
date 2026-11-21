# -*- coding: utf-8 -*-
import zipfile, collections, os, re, sys

PATH = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\89c1ff805ba3097278fbfa9e.epub'
z = zipfile.ZipFile(PATH)
names = z.namelist()
print('entries', len(names))
ext = collections.Counter(os.path.splitext(n)[1].lower() for n in names)
print(dict(ext))
for n in names[:30]:
    print('  ', n, z.getinfo(n).file_size)

opf = [n for n in names if n.lower().endswith('.opf')]
print('--- opf:', opf)
if opf:
    print(z.read(opf[0]).decode('utf-8', 'ignore')[:2000])

# 大图尺寸抽样
try:
    from PIL import Image
    import io
    imgs = [n for n in names if os.path.splitext(n)[1].lower() in ('.jpg', '.jpeg', '.png', '.webp')]
    print('images', len(imgs))
    for n in imgs[:6]:
        im = Image.open(io.BytesIO(z.read(n)))
        print('   ', n, im.size, im.mode, z.getinfo(n).file_size // 1024, 'KB')
    tot = sum(z.getinfo(n).file_size for n in imgs)
    print('image bytes MB', tot / 1048576)
except Exception as e:
    print('IMG ERR', e)
