# -*- coding: utf-8 -*-
"""读 tmpfile.link 上传返回的 JSON，打印下载链接并做一次可达性校验。"""
import io
import json
import os
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')
for f in ['data/tmp/upload_zip.json', 'data/tmp/upload_png.json']:
    if not os.path.exists(f):
        print('--- %s 缺失 ---' % f)
        continue
    t = io.open(f, encoding='utf-8', errors='replace').read().strip()
    print('--- %s ---' % f)
    try:
        d = json.loads(t)
    except Exception:
        print('  解析失败: %s' % t[:400])
        continue
    for k in ('fileName', 'size', 'type', 'uploadedTo', 'downloadLink',
              'downloadLinkEncoded'):
        if k in d:
            print('  %-20s %s' % (k, d[k]))
    link = d.get('downloadLink') or d.get('downloadLinkEncoded')
    if link:
        r = subprocess.run(['curl', '-s', '-o', 'NUL', '-w', '%{http_code} %{size_download}',
                            '-L', link], capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        print('  校验下载: HTTP %s' % (r.stdout or '').strip())
