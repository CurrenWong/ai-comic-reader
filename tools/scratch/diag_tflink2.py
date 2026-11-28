# -*- coding: utf-8 -*-
"""找 tmpfile.link 上能存下"整包"的格式：测 tar / gz / md / 7z 等。"""
import json
import os
import subprocess
import tarfile

os.chdir(r'D:\Project\AI_comic_reader')
os.makedirs('data/tmp/tf_test', exist_ok=True)
# tar：把交付 zip 与图片打包
with tarfile.open('data/tmp/tf_test/bundle.tar', 'w') as t:
    t.add('data/tmp/interp5c/ai_comic_interp_5pages.zip', arcname='ai_comic_interp_5pages.zip')
    t.add('data/tmp/interp5c/interp_pipeline_doc.png', arcname='interp_pipeline_doc.png')
# gz：gzip 压缩 zip
import gzip
with open('data/tmp/interp5c/ai_comic_interp_5pages.zip', 'rb') as f:
    data = f.read()
with gzip.open('data/tmp/tf_test/bundle.zip.gz', 'wb') as f:
    f.write(data)
# md 文本
with open('docs/解读流水线.md', 'w', encoding='utf-8') as f:
    f.write('# 解读流水线（测试文本通道）\n\nok\n')


def up(path, tag):
    r = subprocess.run(['curl', '-s', '-X', 'POST', '-F', 'file=@%s' % path,
                        'https://tmpfile.link/api/upload'], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    t = (r.stdout or '').strip()
    try:
        d = json.loads(t)
        print('[%-8s] %-22s -> %s' % (tag, os.path.basename(path),
                                      d.get('downloadLink') or d.get('raw', '')[:120]))
        return d
    except Exception:
        print('[%-8s] %-22s -> %s' % (tag, os.path.basename(path), t[:120]))
        return {}


up('data/tmp/tf_test/bundle.tar', 'tar')
up('data/tmp/tf_test/bundle.zip.gz', 'gz')
up('docs/解读流水线.md', 'md')
up('data/tmp/interp5c/p0718_p与h对照.jpg', 'jpg')
