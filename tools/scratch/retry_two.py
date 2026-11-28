# -*- coding: utf-8 -*-
"""重传失败的两个文件，打印原始返回。"""
import json
import os
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')
JOBS = [('data/tmp/interp5c/p0718_解读框版v2.jpg', 'page0718_v2_boxed.jpg'),
        ('data/tmp/interp5c/p0875_p与h对照.jpg', 'page0875_ph_compare.jpg'),
        ('data/tmp/interp5c/p0048_解读框版v2.jpg', 'page0048_v2_boxed.jpg')]
for src, name in JOBS:
    r = subprocess.run(['curl', '-s', '-X', 'POST', '-F', 'file=@%s' % src,
                        'https://tmpfile.link/api/upload'], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    t = (r.stdout or '').strip()
    print('--- %s（%.0f KB）' % (name, os.path.getsize(src) / 1024))
    print('    返回: %s' % (t[:300] if t else '(空)'))
    try:
        d = json.loads(t)
        if d.get('downloadLink'):
            v = subprocess.run(['curl', '-s', '-o', 'NUL', '-w', '%{http_code} %{size_download}',
                                '-L', d['downloadLink']], capture_output=True, text=True,
                               encoding='utf-8', errors='replace')
            print('    链接: %s  校验 %s' % (d['downloadLink'], (v.stdout or '').strip()))
    except Exception as e:
        print('    解析失败 %s' % e)
