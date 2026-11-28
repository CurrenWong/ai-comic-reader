# -*- coding: utf-8 -*-
"""排查 tmpfile.link 对 zip 的上传失败：重试大 zip + 对照上传小 zip。"""
import io
import json
import os
import subprocess
import zipfile

os.chdir(r'D:\Project\AI_comic_reader')
os.makedirs('data/tmp/tf_test', exist_ok=True)
# 造一个小 zip（1KB 级）
small = 'data/tmp/tf_test/tiny.zip'
with zipfile.ZipFile(small, 'w') as z:
    z.writestr('a.txt', 'x' * 500)
# 造一个"伪 zip"（改扩展名）用于验证是否按 MIME/扩展名分流
fake = 'data/tmp/tf_test/fake.zip.bin'
with open(fake, 'wb') as f:
    f.write(open('data/tmp/interp5c/ai_comic_interp_5pages.zip', 'rb').read()[:200000])


def up(path, tag):
    out = 'data/tmp/tf_%s.json' % tag
    r = subprocess.run(['curl', '-s', '-X', 'POST', '-F', 'file=@%s' % path,
                        'https://tmpfile.link/api/upload'], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    t = (r.stdout or '').strip()
    try:
        d = json.loads(t)
    except Exception:
        d = {'raw': t[:300]}
    print('[%s] %s' % (tag, os.path.basename(path)))
    print('   %s' % (d.get('downloadLink') or d.get('raw')))
    return d


up('data/tmp/interp5c/ai_comic_interp_5pages.zip', 'zip_retry')
up(small, 'zip_small')
up(fake, 'bin_fake')
