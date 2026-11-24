# -*- coding: utf-8 -*-
"""摸清 tagger 仓库结构、config、权重键，以便自己搭模型（仓库里没有 model.py）。"""
import json
import os
import urllib.request

D = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
print('--- config.json ---')
print(open(os.path.join(D, 'config.json'), encoding='utf-8').read())

print('--- 仓库文件列表 ---')
r = urllib.request.urlopen('https://huggingface.co/api/models/'
                           'SmilingWolf/wd-eva02-large-tagger-v3', timeout=40)
j = json.loads(r.read().decode('utf-8'))
for s in j.get('siblings', []):
    print('   ', s['rfilename'])

print('\n--- safetensors 键 ---')
from safetensors import safe_open
p = os.path.join(D, 'model.safetensors')
with safe_open(p, framework='pt') as f:
    keys = list(f.keys())
print('共 %d 个张量' % len(keys))
for k in keys[:12]:
    print('   ', k)
print('   ...')
for k in keys[-12:]:
    print('   ', k)
print('\n头/尾相关键:')
for k in keys:
    if any(x in k for x in ['head', 'fc', 'class', 'norm.', 'head.weight']):
        print('   ', k)
