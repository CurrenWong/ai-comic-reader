# -*- coding: utf-8 -*-
"""检查本地 HF 缓存 + 直连下载可行性。"""
import json
import os
import urllib.request
import urllib.error

CACHE = os.path.join(os.path.expanduser('~'), '.cache', 'huggingface', 'hub')
print('--- 本地 HF 缓存 ---')
if os.path.isdir(CACHE):
    for d in sorted(os.listdir(CACHE)):
        if d.startswith('models--'):
            full = os.path.join(CACHE, d)
            sz = 0
            n = 0
            for root, _, files in os.walk(full):
                for f in files:
                    if not f.endswith('.lock'):
                        try:
                            sz += os.path.getsize(os.path.join(root, f))
                            n += 1
                        except OSError:
                            pass
            print('  %-52s %5.1f MB  %d 文件' % (d[8:], sz / 1048576, n))
else:
    print('  无缓存目录:', CACHE)

print('\n--- token ---')
tok = os.environ.get('HF_TOKEN') or os.environ.get('HUGGING_FACE_HUB_TOKEN')
tokf = os.path.join(CACHE, 'token')
print('  env HF_TOKEN:', '有' if tok else '无')
print('  token 文件:', tokf, '存在' if os.path.exists(tokf) else '无')

FILES = [
    ('https://hf-mirror.com', 'deepghs/anime_caformer_metered', 'config.json'),
    ('https://hf-mirror.com', 'deepghs/anime_clip_vit_large_pytorch', 'config.json'),
    ('https://huggingface.co', 'deepghs/anime_caformer_metered', 'config.json'),
    ('https://hf-mirror.com', 'google/siglip2-so400m-patch16-224', 'config.json'),
]
print('\n--- 直接取文件（resolve） ---')
for host, repo, fn in FILES:
    url = '%s/%s/resolve/main/%s' % (host, repo, fn)
    req = urllib.request.Request(url)
    if tok:
        req.add_header('Authorization', 'Bearer ' + tok)
    try:
        r = urllib.request.urlopen(req, timeout=30)
        body = r.read()[:300].decode('utf-8', 'replace')
        print('  HTTP %s  %s' % (r.status, url))
        print('       ', body.replace('\n', ' ')[:220])
    except urllib.error.HTTPError as e:
        print('  HTTP %s  %s' % (e.code, url))
    except Exception as e:
        print('  FAIL %s  %s' % (str(e)[:50], url))
