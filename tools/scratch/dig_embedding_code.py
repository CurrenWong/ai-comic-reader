# -*- coding: utf-8 -*-
"""看 step06b 的编码与集成实现：模型 ID / 预处理 / 维度 / 归一化 / 集成怎么合分。"""
import io
import os
import re

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
t = io.open('tools/pipeline/step06b_head_identity.py', encoding='utf-8').read()
print('=== step06b_head_identity.py（%d 字符）关键片段 ===' % len(t))

KEYS = ['MODELS', 'model_name', 'AutoModel', 'AutoProcessor', 'processor(',
        'resize', '224', 'normalize', 'norm', 'ensemble', 'whiten', 'PCA',
        'quantile', 'mean(', 'stack', 'dot', 'cos']
lines = t.splitlines()
for i, ln in enumerate(lines):
    if any(k in ln for k in KEYS) and not ln.strip().startswith('#'):
        print('%4d| %s' % (i + 1, ln.rstrip()[:130]))

print('\n=== 已算好的嵌入文件（维度反推）===')
import json
for f in ['emb_siglipbasepatch16224', 'emb_clipvitbasepatch32', 'emb_dinov2small',
          'emb_eva02_r224']:
    npy = os.path.join('data/tmp', f + '.npy')
    js = os.path.join('data/tmp', f + '.json')
    if os.path.exists(npy):
        meta = json.load(open(js, encoding='utf-8')) if os.path.exists(js) else {}
        n = len(meta) if isinstance(meta, list) else meta.get('n') if isinstance(meta, dict) else '?'
        print('   %-28s %8.2f MB  条数 %s' % (f, os.path.getsize(npy) / 1048576, n))
        if isinstance(meta, dict):
            print('        keys: %s' % list(meta.keys())[:8])

print('\n=== emb_extra_*（补算的 54 锚点）===')
for f in sorted(os.listdir('data/tmp')):
    if f.startswith('emb_extra') and f.endswith('.npy'):
        print('   %-40s %7.1f KB' % (f, os.path.getsize(os.path.join('data/tmp', f)) / 1024))
