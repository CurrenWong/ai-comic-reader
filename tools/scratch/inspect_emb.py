# -*- coding: utf-8 -*-
"""盘点现有 embedding 资产 + 真值表结构，决定要不要重算 3414 张头图。"""
import io
import json
import os

import numpy as np

os.chdir(r'D:\Project\AI_comic_reader')

for tag in ['emb_siglipbasepatch16224', 'emb_extra_siglipbasepatch16224',
            'panel_emb_siglip', 'emb_clipvitbasepatch32', 'emb_dinov2small']:
    npy = 'data/tmp/%s.npy' % tag
    js = 'data/tmp/%s.json' % tag
    if not os.path.exists(npy):
        print('%-32s (无)' % tag)
        continue
    a = np.load(npy)
    print('%-32s %s  norm_mean=%.4f' % (tag, a.shape, float(np.linalg.norm(a, axis=1).mean())))
    if os.path.exists(js):
        d = json.load(io.open(js, encoding='utf-8'))
        if isinstance(d, dict):
            print('     json dict keys:', list(d)[:8], '...n=%d' % len(d))
        else:
            print('     json list n=%d, sample:' % len(d), d[:3])

print('\n--- emb_siglipbasepatch16224.json 前 5 条 ---')
d = json.load(io.open('data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))
print(json.dumps(d[:5] if isinstance(d, list) else d, ensure_ascii=False)[:600])

print('\n--- truth_final.json 结构 ---')
t = json.load(io.open('data/truth_final.json', encoding='utf-8'))
print('top keys:', list(t))
print('total:', t.get('total'))
p = t.get('person', {})
for k, v in p.items():
    ks = {kk: (vv if not isinstance(vv, (list, dict)) else
               (('list len=%d, sample=%s' % (len(vv), vv[:3])) if isinstance(vv, list)
                else ('dict keys=%s' % list(vv)[:6])))
          for kk, vv in v.items()}
    print(' ', k, '->', ks)

print('\n--- heads_v4 头图数量 ---')
n = 0
for f in os.listdir('chars/temp/heads_v4'):
    if f.lower().endswith(('.jpg', '.png', '.jpeg')):
        n += 1
print('chars/temp/heads_v4 图片数:', n)
