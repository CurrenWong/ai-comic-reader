# -*- coding: utf-8 -*-
"""收尾：清单补 PDF 链接并重传；PDF 与清单同步到 Y:\\copawdata；清理测试残留。"""
import io
import json
import os
import re
import shutil
import subprocess
import time

os.chdir(r'D:\Project\AI_comic_reader')
pdf_link = io.open('data/tmp/pdf_link.txt', encoding='utf-8').read().strip()
lp = 'data/tmp/tf_upload/links.md'
t = io.open(lp, encoding='utf-8').read()
if pdf_link not in t:
    t += ('\n## 一份打包（PDF，13 页图，9.4 MB）\n\n%s\n'
          '\n> 压缩包（zip）tmpfile.link 拒收，原件在 `Y:\\copawdata\\五页解读_口径A全套.zip`。\n' % pdf_link)
io.open(lp, 'w', encoding='utf-8').write(t)


def upload(path, tries=4):
    for i in range(tries):
        r = subprocess.run(['curl', '-s', '-X', 'POST', '-F', 'file=@%s' % path,
                            'https://tmpfile.link/api/upload'], capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        m = re.search(r'"downloadLink"\s*:\s*"([^"]+)"', (r.stdout or '').strip())
        if m:
            return m.group(1)
        time.sleep(3)
    return None


new_links = upload(lp)
print('清单(含PDF)链接: %s' % new_links)
if new_links:
    v = subprocess.run(['curl', '-s', '-o', 'NUL', '-w', '%{http_code} %{size_download}', '-L',
                        new_links], capture_output=True, text=True, encoding='utf-8',
                       errors='replace')
    print('校验: HTTP %s' % (v.stdout or '').strip())

# 同步到 Y 盘
Y = r'\\192.168.31.36\Data\copawdata'
for src, name in [('data/tmp/tf_upload/interp_all_in_one.pdf', 'interp_all_in_one.pdf'),
                  (lp, 'links.md')]:
    d = os.path.join(Y, name)
    shutil.copy2(src, d)
    print('Y 盘: %s (%.1f MB)' % (name, os.path.getsize(d) / 1048576))

# 清理测试残留
for p in ['data/tmp/tf_test', 'data/tmp/tf_upload/ai_comic_interp_5pages.zip',
          'data/tmp/interp5c/ai_comic_interp_5pages.zip',
          'data/tmp/interp5c/interp_pipeline_doc.png']:
    if os.path.isdir(p):
        shutil.rmtree(p, ignore_errors=True)
    elif os.path.exists(p):
        os.remove(p)
print('测试残留已清理')
