# -*- coding: utf-8 -*-
"""找：① 本地 SigLIP/DINOv2 缓存在哪 ② 镜像上有哪些 anime 模型。"""
import glob
import json
import os
import urllib.parse
import urllib.request
import urllib.error

print('--- HF 相关环境变量 ---')
for k, v in sorted(os.environ.items()):
    if 'HF' in k.upper() or 'HUGGING' in k.upper() or 'TRANSFORMERS' in k.upper():
        print('  %s = %s' % (k, v))

print('\n--- 本地模型缓存搜索 ---')
roots = [os.path.join(os.path.expanduser('~'), '.cache', 'huggingface'),
         os.path.join(os.path.expanduser('~'), '.cache'),
         r'C:\Users\curre\.conda', r'D:\Project\AI_comic_reader']
pat = 'models--*'
for r in roots[:2]:
    for d in glob.glob(os.path.join(r, 'hub', pat)):
        print('  ', d)
for d in glob.glob(r'C:\Users\curre\.cache\huggingface\*'):
    print('  cache:', d)
hits = glob.glob(r'C:\Users\curre\**\models--google--siglip*', recursive=False)
print('  siglip 直接命中:', hits)
for base in [r'C:\Users\curre\.cache', r'C:\Users\curre\.conda', r'D:\Project\AI_comic_reader']:
    h = glob.glob(base + r'\**\models--google--siglip-base-patch16-224', recursive=True)
    if h:
        print('  找到 SigLIP 缓存:', h[:3])
        break


def get(url, timeout=30):
    try:
        r = urllib.request.urlopen(url, timeout=timeout)
        return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b''
    except Exception as e:
        return 'ERR:' + str(e)[:40], b''


print('\n--- hf-mirror 搜索 anime 模型 ---')
for q in ['anime_clip', 'anime caformer', 'anime character']:
    u = 'https://hf-mirror.com/api/models?search=' + urllib.parse.quote(q) + '&limit=20'
    st, b = get(u)
    print('  query=%-18s HTTP %s' % (q, st))
    if st == 200:
        try:
            for m in json.loads(b.decode('utf-8')):
                print('     ', m.get('modelId'), '| downloads', m.get('downloads'))
        except Exception as e:
            print('      解析失败', e)

print('\n--- 试若干仓库名（取 config.json） ---')
REPOS = ['animelab/anime-clip', 'deepghs/anime_clip_vit_large_pytorch',
         'deepghs/anime_caformer_metered', 'hf-hub/deepghs/anime_clip_vit_large_pytorch',
         'SmilingWolf/wd-swinv2-tagger-v3', 'deepghs/wd-eva02-large-tagger-v3']
for repo in REPOS:
    for host in ['https://hf-mirror.com', 'https://huggingface.co']:
        st, b = get('%s/%s/resolve/main/config.json' % (host, repo))
        if st == 200:
            j = json.loads(b.decode('utf-8'))
            print('  OK  %-45s [%s] %s' % (repo, host, str(j)[:150]))
            break
    else:
        print('  --  %-45s 两边都没拿到（最后状态 %s）' % (repo, st))
