# -*- coding: utf-8 -*-
"""探路：依赖、HF 连通性、候选动漫专用编码器是否存在。"""
import json
import urllib.request
import urllib.error

print('--- 依赖 ---')
for m in ['timm', 'open_clip', 'transformers', 'torch', 'huggingface_hub', 'PIL']:
    try:
        mod = __import__(m)
        print('  %-18s %s' % (m, getattr(mod, '__version__', '?')))
    except Exception as e:
        print('  %-18s MISSING (%s)' % (m, type(e).__name__))

CANDS = [
    'deepghs/anime_caformer_metered',
    'deepghs/anime_clip_vit_large_pytorch',
    'deepghs/anime_clip_vit_h_pytorch',
    'deepghs/anime_clip_vit_b32_pytorch',
    'deepghs/anime_bert_base',
    'google/siglip2-so400m-patch16-224',
]
HOSTS = ['https://hf-mirror.com', 'https://huggingface.co']
print('\n--- 连通性 ---')
for h in HOSTS:
    try:
        r = urllib.request.urlopen(h + '/api/models/deepghs/anime_caformer_metered',
                                   timeout=25)
        print('  %-26s HTTP %s' % (h, r.status))
    except Exception as e:
        print('  %-26s FAIL %s' % (h, str(e)[:70]))

print('\n--- 候选模型（查 hf-mirror） ---')
for c in CANDS:
    ok = False
    for h in HOSTS:
        try:
            r = urllib.request.urlopen(h + '/api/models/' + c, timeout=25)
            j = json.loads(r.read().decode('utf-8'))
            files = [(s['rfilename']) for s in j.get('siblings', [])]
            big = [f for f in files if f.endswith(('.bin', '.safetensors', '.pt', '.pth'))]
            print('  %-42s OK  下载文件 %d 个  例: %s'
                  % (c, len(files), ', '.join(big[:3]) if big else '无'))
            ok = True
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            print('  %-42s HTTP %s' % (c, e.code))
        except Exception as e:
            print('  %-42s FAIL %s' % (c, str(e)[:60]))
    if not ok:
        print('  %-42s 未找到' % c)
