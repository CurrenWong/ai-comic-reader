# -*- coding: utf-8 -*-
import zipfile, re, io, os, collections
from PIL import Image

PATH = r'C:\Users\curre\.copaw\workspaces\J6c4mu\media\89c1ff805ba3097278fbfa9e.epub'
OUT = os.path.dirname(os.path.abspath(__file__))
z = zipfile.ZipFile(PATH)
names = z.namelist()

# 1) ncx 目录
ncx = [n for n in names if n.endswith('.ncx')][0]
x = z.read(ncx).decode('utf-8', 'ignore')
labs = re.findall(r'<text>(.*?)</text>', x)
print('TOC labels', len(labs))
for l in labs[:40]:
    print('   ', l)

# 2) 每个 html 的可见文字量与图片数
rows = []
for n in sorted(n for n in names if n.endswith('.html')):
    h = z.read(n).decode('utf-8', 'ignore')
    txt = re.sub(r'<[^>]+>', '', h)
    txt = re.sub(r'\s+', '', txt).strip()
    imgs = re.findall(r'<img[^>]+src="([^"]+)"', h)
    rows.append((n, len(txt), len(imgs)))
print('html files', len(rows), 'total text chars', sum(r[1] for r in rows), 'total img refs', sum(r[2] for r in rows))
print('sample rows:')
for r in rows[:8]:
    print('   ', r)
print('text chars distro', collections.Counter(min(r[1] // 50 * 50, 500) for r in rows))

# 3) 第一个有大量图的 html 原文
big = max(rows, key=lambda r: r[2])
print('biggest html', big)
h = z.read(big[0]).decode('utf-8', 'ignore')
print(h[:1200])

# 4) 导出样本页
def dump(htmlname, tag):
    h = z.read(htmlname).decode('utf-8', 'ignore')
    srcs = re.findall(r'<img[^>]+src="([^"]+)"', h)
    base = os.path.dirname(htmlname)
    for i, s in enumerate(srcs[:6]):
        p = os.path.normpath(os.path.join(base, s)).replace('\\', '/')
        try:
            data = z.read(p)
        except KeyError:
            continue
        im = Image.open(io.BytesIO(data)).convert('RGB')
        fn = os.path.join(OUT, 'sample_%s_%d.jpg' % (tag, i))
        im.save(fn, quality=88)
        print('  ->', fn, im.size)

dump('text/part0005.html', 'p5')
dump(big[0], 'big')
