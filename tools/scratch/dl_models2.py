# -*- coding: utf-8 -*-
"""urllib 直取（绕开 huggingface_hub 的证书问题）：动漫 tagger + SigLIP2-large。"""
import json
import os
import sys
import time
import urllib.request

DEST = r'D:\hf_cache\models_local'
os.makedirs(DEST, exist_ok=True)


def api_files(repo):
    u = 'https://huggingface.co/api/models/' + repo
    r = urllib.request.urlopen(u, timeout=40)
    j = json.loads(r.read().decode('utf-8'))
    return [s['rfilename'] for s in j.get('siblings', [])]


def dl(repo, fname, dest_dir):
    out = os.path.join(dest_dir, fname.replace('/', '__'))
    if os.path.exists(out) and os.path.getsize(out) > 0:
        print('   已存在 %-28s %6.1f MB' % (fname, os.path.getsize(out) / 1048576))
        return out
    url = 'https://huggingface.co/%s/resolve/main/%s' % (repo, fname)
    t0 = time.time()
    tmp = out + '.part'
    try:
        with urllib.request.urlopen(url, timeout=120) as r, open(tmp, 'wb') as f:
            total = int(r.headers.get('Content-Length', 0))
            got = 0
            last = 0
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
                got += len(b)
                if got - last > 60 << 20:
                    last = got
                    print('     ... %.0f / %.0f MB' % (got / 1048576,
                                                     total / 1048576), flush=True)
        os.replace(tmp, out)
        print('   OK %-28s %6.1f MB  %.0fs' % (fname, os.path.getsize(out) / 1048576,
                                              time.time() - t0))
        return out
    except Exception as e:
        print('   FAIL %-28s %s' % (fname, str(e)[:120]))
        if os.path.exists(tmp):
            os.remove(tmp)
        return None


JOBS = [
    ('SmilingWolf/wd-eva02-large-tagger-v3',
     ['config.json', 'model.py', 'selected_tags.csv', 'special_tokens.csv',
      'model.safetensors'], 'wd-eva02-large-tagger-v3'),
    ('google/siglip2-large-patch16-384',
     ['config.json', 'preprocessor_config.json', 'model.safetensors'],
     'siglip2-large-384'),
]

for repo, files, sub in JOBS:
    d = os.path.join(DEST, sub)
    os.makedirs(d, exist_ok=True)
    print('\n=== %s -> %s ===' % (repo, d), flush=True)
    try:
        fs = api_files(repo)
        print('  仓库文件 %d 个' % len(fs))
        for f in files:
            if f in fs or True:
                dl(repo, f, d)
    except Exception as e:
        print('  API 失败:', str(e)[:150])
        for f in files:
            dl(repo, f, d)
print('\n完成。目录内容:')
for root, _, fs in os.walk(DEST):
    for f in fs:
        p = os.path.join(root, f)
        print('   %-62s %6.1f MB' % (p, os.path.getsize(p) / 1048576))
