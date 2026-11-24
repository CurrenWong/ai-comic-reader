# -*- coding: utf-8 -*-
"""缓存清单 + huggingface.co 直连能力 + anime 模型候选。"""
import json
import os
import urllib.parse
import urllib.request
import urllib.error

CACHE = r'D:\hf_cache\hub'
print('--- 本地缓存 %s ---' % CACHE)
if os.path.isdir(CACHE):
    for d in sorted(os.listdir(CACHE)):
        if d.startswith('models--'):
            sz = n = 0
            for root, _, files in os.walk(os.path.join(CACHE, d)):
                for f in files:
                    if not f.endswith('.lock'):
                        try:
                            sz += os.path.getsize(os.path.join(root, f))
                            n += 1
                        except OSError:
                            pass
            print('  %-56s %6.1f MB  %d 文件' % (d[8:], sz / 1048576, n))


def get(url, timeout=30, head=False):
    req = urllib.request.Request(url, method='HEAD' if head else 'GET')
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read() if not head else b''
    except urllib.error.HTTPError as e:
        return e.code, b''
    except Exception as e:
        return 'ERR:' + str(e)[:40], b''


print('\n--- huggingface.co API 搜索 ---')
for q in ['anime_clip', 'anime', 'caformer', 'character recognition anime']:
    u = 'https://huggingface.co/api/models?search=' + urllib.parse.quote(q) + '&limit=25'
    st, b = get(u)
    print('  query=%-24s HTTP %s' % (q, st))
    if st == 200:
        try:
            for m in json.loads(b.decode('utf-8')):
                if m.get('downloads', 0) > 200:
                    print('      %-52s dl=%s' % (m.get('modelId'), m.get('downloads')))
        except Exception as e:
            print('      解析失败', e)

print('\n--- 候选仓库 config.json（huggingface.co 直连） ---')
REPOS = ['SmilingWolf/wd-eva02-large-tagger-v3',
         'SmilingWolf/wd-swinv2-tagger-v3',
         'SmilingWolf/wd-vit-large-tagger-v3',
         'SmilingWolf/wd-clip-vit-large-tagger-v3',
         'google/siglip2-so400m-patch16-224',
         'google/siglip2-large-patch16-384',
         'deepghs/anime_clip_vit_large_pytorch',
         'animelab/anime-clip',
         'hf-hub/mtls/clip-ViT-B-32-laion2B-s34B-b79K']
for r in REPOS:
    st, b = get('https://huggingface.co/%s/resolve/main/config.json' % r)
    if st == 200:
        print('  OK   %-46s %s' % (r, b.decode('utf-8', 'replace')[:110].replace('\n', ' ')))
    else:
        print('  --   %-46s HTTP %s' % (r, st))

print('\n--- GitHub（anime-clip 权重在 release 上） ---')
for u in ['https://github.com/animelab/anime-clip',
          'https://api.github.com/repos/animelab/anime-clip/releases/latest',
          'https://api.github.com/repos/SmilingWolf/wd-tagger']:
    st, b = get(u)
    print('  HTTP %-5s %s' % (st, u))
    if st == 200 and 'releases/latest' in u:
        try:
            j = json.loads(b.decode('utf-8'))
            print('      tag:', j.get('tag_name'))
            for a in j.get('assets', []):
                print('      asset: %-28s %.1f MB' % (a['name'], a['size'] / 1048576))
        except Exception as e:
            print('      解析失败', e)
