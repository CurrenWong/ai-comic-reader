# -*- coding: utf-8 -*-
"""诊断：①框图用什么方法（读 prompt/代码取证）②和切头方法是否一致
   ③零成本对照：现有 heads_v4 紧裁剪头图 vs 我从人物框"上 55%"导出的头图，检索质量差多少
"""
import io
import json
import os
import re
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')

print('=' * 70)
print('① 取证：切头方法（step06_heads.py）')
print('=' * 70)
src = io.open('tools/pipeline/step06_heads.py', encoding='utf-8').read()
m = re.search(r'PROMPT\s*=\s*"""(.*?)"""', src, re.S)
print(m.group(1)[:900] if m else '（未取到 PROMPT）')
print('\n输入粒度：', '整页图' if 'img_path' in src else '?')
for line in src.splitlines():
    if any(k in line for k in ('ask_img', 'heads_v4', 'crop', 'onnx', 'yunet')):
        print('   ', line.strip()[:110])

print()
print('=' * 70)
print('② 取证：我这次框图的方法（pilot5_joint.py 的 prompt）')
print('=' * 70)
src2 = io.open('tools/scratch/pilot5_joint.py', encoding='utf-8').read()
m2 = re.search(r'PROMPT\s*=\s*"""(.*?)"""', src2, re.S)
print(m2.group(1)[:700] if m2 else '（未取到）')
print('\n输入粒度：**panel 裁图**（从整页按 panel bbox 再裁一次）')
for line in src2.splitlines():
    if 'crop(' in line or 'person' in line.lower() and 'bbox' in line:
        print('   ', line.strip()[:110])
src3 = io.open('tools/scratch/pilot5_link.py', encoding='utf-8').read()
for line in src3.splitlines():
    if '0.55' in line or 'head' in line and 'crop' in line:
        print('   [pilot5_link]', line.strip()[:110])

print()
print('=' * 70)
print('③ 对照实验：heads_v4 的紧裁剪 vs 我导出的头图')
print('=' * 70)
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: p for p, v in T['person'].items() for e in v['entries']}
FIN = json.load(io.open('data/tmp/pilot5/final.json', encoding='utf-8'))

# heads_v4 的 (页, 格) 覆盖
hp = defaultdict(list)
for f in sorted(os.listdir('chars/temp/heads_v4')):
    mm = re.match(r'(\d+)_(\d+)_(\d+)\.', f)
    if mm:
        hp[(int(mm.group(1)), int(mm.group(2)))].append(f)

print('试点 5 页：VLM panel 数 vs heads_v4 里出现的格号')
for r in FIN:
    pg = r['page']
    panels = [p for p in r['panels_meta'] if p.get('bbox')]
    idxs = sorted({k[1] for k in hp if k[0] == pg})
    print('  p%04d：VLM 格数 %d ｜ heads_v4 用到的格号 %s ｜ 该页头图 %d 张（已命名 %d）'
          % (pg, len(panels), idxs,
             sum(len(hp[k]) for k in hp if k[0] == pg),
             sum(1 for k in hp if k[0] == pg for f in hp[k]
                 if 'chars/temp/heads_v4/' + f in ident)))
    for i, p in enumerate(panels, 1):
        hf = hp.get((pg, i), [])
        if hf:
            nm = [ident.get('chars/temp/heads_v4/' + f) for f in hf]
            print('      格%d bbox=%s → heads_v4 %d 张 名字=%s'
                  % (i, [int(x) for x in p['bbox']], len(hf), [x or '未命名' for x in nm]))

# 我导出的头图 vs heads_v4 头图的文件尺寸（裁剪粒度对比）
print('\n裁剪粒度对比（同页同格）：')
for r in FIN[:2]:
    pg = r['page']
    mine = [p for p in r['persons'] if p['panel'] == 1][:3]
    for p in mine:
        from PIL import Image
        try:
            w1, h1 = Image.open(p['head_path']).size
        except Exception:
            w1 = h1 = 0
        print('  p%04d 格1 我的头图 %-22s %dx%d' % (pg, os.path.basename(p['head_path']), w1, h1))
    for i in [1]:
        for f in hp.get((pg, i), [])[:3]:
            from PIL import Image
            w2, h2 = Image.open('chars/temp/heads_v4/' + f).size
            print('  p%04d 格1 heads_v4 %-19s %dx%d' % (pg, f, w2, h2))
