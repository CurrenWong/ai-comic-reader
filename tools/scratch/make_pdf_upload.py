# -*- coding: utf-8 -*-
"""把所有交付图拼成一份多页 PDF（tmpfile.link 的压缩包通道坏了，PDF 通道可用），
   上传后校验，并把 PDF 链接补进 links.md 再上传一次。"""
import io
import os
import subprocess
import time

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')
SRC = 'data/tmp/interp5c'
PAGES = ['0048', '0236', '0718', '0875', '0957']
FILES = [os.path.join(SRC, 'p%s_解读框版v2.jpg' % pg) for pg in PAGES]
FILES += [os.path.join(SRC, 'p%s_p与h对照.jpg' % pg) for pg in PAGES]
FILES += [os.path.join(SRC, 'p0957_下半_放大.jpg'),
          'docs/png/五页解读流程测试_完整重跑.png',
          'docs/png/解读流水线.png']
imgs = []
for f in FILES:
    if os.path.exists(f):
        imgs.append(Image.open(f).convert('RGB'))
print('拼入 %d 页' % len(imgs))
pdf = 'data/tmp/tf_upload/interp_all_in_one.pdf'
imgs[0].save(pdf, save_all=True, append_images=imgs[1:], resolution=150.0, quality=88)
print('PDF: %s %.1f MB' % (pdf, os.path.getsize(pdf) / 1048576))


def upload(path, tries=4):
    for i in range(tries):
        r = subprocess.run(['curl', '-s', '-X', 'POST', '-F', 'file=@%s' % path,
                            'https://tmpfile.link/api/upload'], capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        try:
            d = json.loads((r.stdout or '').strip())
        except Exception:
            d = {'raw': (r.stdout or '')[:120]}
        if d.get('downloadLink'):
            return d
        time.sleep(3)
    return d


d = upload(pdf)
link = d.get('downloadLink')
if link:
    r = subprocess.run(['curl', '-s', '-o', 'NUL', '-w', '%{http_code} %{size_download}', '-L', link],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('PDF 链接: %s\n校验: HTTP %s' % (link, (r.stdout or '').strip()))
else:
    print('PDF 上传失败: %s' % (d.get('raw') or '')[:150])

# 把 PDF 链接补进清单再上传
lp = 'data/tmp/tf_upload/links.md'
if os.path.exists(lp) and link:
    t = io.open(lp, encoding='utf-8').read()
    t = t.replace('|---|---|---|---|', '|---|---|---|---|')
    t += '\n## 一份打包（PDF 版，13 页图）\n\n%s\n' % link
    io.open(lp, 'w', encoding='utf-8').write(t)
    d2 = upload(lp)
    print('清单(带PDF)链接: %s' % d2.get('downloadLink'))
