# -*- coding: utf-8 -*-
"""取 PDF 上传的原始响应并宽松解析出链接。"""
import json
import os
import re
import subprocess
import time

os.chdir(r'D:\Project\AI_comic_reader')
pdf = 'data/tmp/tf_upload/interp_all_in_one.pdf'
for i in range(4):
    r = subprocess.run(['curl', '-s', '-X', 'POST', '-F', 'file=@%s' % pdf,
                        'https://tmpfile.link/api/upload'], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    t = (r.stdout or '').strip()
    print('第%d次 原始响应(%d 字符): %s' % (i + 1, len(t), t[:200]))
    m = re.search(r'"downloadLink"\s*:\s*"([^"]+)"', t)
    if m:
        link = m.group(1)
        v = subprocess.run(['curl', '-s', '-o', 'NUL', '-w', '%{http_code} %{size_download}',
                            '-L', link], capture_output=True, text=True, encoding='utf-8',
                           errors='replace')
        print('\nPDF 链接: %s\n校验: HTTP %s' % (link, (v.stdout or '').strip()))
        io = open('data/tmp/pdf_link.txt', 'w', encoding='utf-8')
        io.write(link)
        io.close()
        break
    time.sleep(3)
