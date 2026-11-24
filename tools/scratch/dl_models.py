# -*- coding: utf-8 -*-
"""下载：WD anime tagger (eva02-large) + SigLIP2-large-384，并看一眼 model.py。"""
import os
import sys
import time

os.environ['HF_ENDPOINT'] = 'https://huggingface.co'   # 镜像的 api 被限流，直连 co 可用
from huggingface_hub import snapshot_download

REPOS = [
    ('SmilingWolf/wd-eva02-large-tagger-v3',
     ['*.py', '*.json', '*.csv', '*.safetensors', '*.txt', '*.md']),
    ('google/siglip2-large-patch16-384', None),
]
for repo, pats in REPOS:
    t0 = time.time()
    print('下载', repo, flush=True)
    try:
        p = snapshot_download(repo, allow_patterns=pats,
                              max_workers=4)
        sz = sum(os.path.getsize(os.path.join(r, f))
                 for r, _, fs in os.walk(p) for f in fs
                 if not f.endswith('.lock'))
        print('  OK %.1f MB  用时 %.0fs  -> %s' % (sz / 1048576, time.time() - t0, p),
              flush=True)
    except Exception as e:
        print('  FAIL %s: %s' % (repo, str(e)[:200]), flush=True)

# 看 model.py 怎么用
import glob
d = glob.glob(r'D:\hf_cache\hub\models--SmilingWolf--wd-eva02-large-tagger-v3\snapshots\*')
if d:
    mp = os.path.join(d[0], 'model.py')
    if os.path.exists(mp):
        print('\n--- model.py 关键片段 ---')
        txt = io.open(mp, encoding='utf-8').read() if False else open(
            mp, encoding='utf-8').read()
        for i, l in enumerate(txt.splitlines()):
            if any(k in l for k in ['import', 'class ', 'def ', 'timm', 'from_pretrained',
                                    'create_model', 'num_classes', 'load_state_dict']):
                print('  %3d| %s' % (i + 1, l[:120]))
