# -*- coding: utf-8 -*-
"""挖素材：① 三模型各自表现 ② 集成口径 ③ 头图向量化细节（模型/预处理/维度）。"""
import json
import os
import re

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

print('=== data/tmp 下各口径自检 summary ===')
for f in ['id_ens.jsonl.summary.json', 'id_top3.jsonl.summary.json',
          'id_whiten.jsonl.summary.json', 'heads_v4_identity.jsonl.summary.json']:
    p = os.path.join('data/tmp', f)
    if os.path.exists(p):
        print('\n--- %s ---' % f)
        print(open(p, encoding='utf-8').read()[:1200])

print('\n=== docs/五角色识别覆盖率.md ===')
print(open('docs/五角色识别覆盖率.md', encoding='utf-8').read()[:3000])

print('\n=== FINDINGS.md 里各模型数字 ===')
t = open('docs/FINDINGS.md', encoding='utf-8').read()
for m in re.finditer(r'.{0,120}(SigLIP|CLIP|DINOv2).{0,200}', t):
    s = m.group(0).replace('\n', ' ')
    if any(k in s for k in ['%', '留一', '判对', '精度', '准确']):
        print('   %s' % s[:290])
