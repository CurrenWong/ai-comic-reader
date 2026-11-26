# -*- coding: utf-8 -*-
"""为「反例基准」切头：在 VLM 具名为**其他主要角色**的格上跑本地 YOLO（0 API）。
   输出 data/tmp/neg_heads/ + data/tmp/neg_pool.json（含标签与来源格）"""
import io
import json
import os
import sys
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
sys.path.insert(0, os.path.join(os.getcwd(), 'tools', 'pipeline'))
from PIL import Image  # noqa: E402
import step06_heads as S  # noqa: E402

FIVE = {'清凝', '老君', '无限', '玄离', '明王'}
MAJOR = ['罗小白', '罗小黑', '谛听', '阿根', '山新', '比丢', '青丘', '若水', '鹤老', '皇受']
OUT = 'data/tmp/neg_heads'
os.makedirs(OUT, exist_ok=True)
K_PER_CHAR = 70

# ---- 收集：每格「唯一具名 = 某个其他主要角色」 ----
cand = defaultdict(list)
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    pg = None
    for part in str(r.get('file') or '').replace('\\', '/').split('/'):
        if part.startswith('p') and part[1:5].isdigit():
            pg = int(part[1:5])
    if pg is None or pg not in idx:
        continue
    for pn in ((r.get('vlm') or {}).get('panels') or []):
        if not pn.get('bbox'):
            continue
        nm = [str(c.get('name')) for c in (pn.get('chars') or [])
              if c.get('name') and not str(c.get('name')).startswith('unknown')]
        u = sorted(set(nm))
        if len(u) == 1 and u[0] in MAJOR and not (set(u) & FIVE):
            cand[u[0]].append((pg, str(pn.get('id')), [float(v) for v in pn['bbox']]))
print('可切格数（每角色唯一具名）：%s' % {k: len(v) for k, v in sorted(cand.items())})

T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
pos_set = {e['file'] for v in T['person'].values() for e in v['entries']}
items = []
n_pan = 0
for char, lst in cand.items():
    for pg, pid, bbox in lst[:K_PER_CHAR]:
        im = Image.open(idx[pg]['file']).convert('RGB')
        W, H = im.size
        x, y, w, h = bbox
        crop = im.crop((int(x / 1000 * W), int(y / 1000 * H), int((x + w) / 1000 * W),
                        int((y + h) / 1000 * H)))
        big = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
        bw, bh = big.size
        boxes, scores = S.detect_tiled(big, 0.25)
        kept = S.filter_boxes(boxes, scores, bw, bh)
        if not kept:
            continue
        n_pan += 1
        for k, (a, b, c, d, sc) in enumerate(sorted(kept, key=lambda t: -(t[2] * t[3]))[:3], 1):
            f = '%s/p%04d_%s_%d.jpg' % (OUT, pg, pid, k)
            big.crop((a, b, c, d)).save(f, quality=92)
            items.append({'file': f, 'char': char, 'page': pg, 'panel': pid,
                          'score': round(sc, 3), 'size': [c - a, d - b]})
        if n_pan % 40 == 0:
            print('  ... 已切 %d 格 / %d 头' % (n_pan, len(items)), flush=True)

print('\n切了 %d 格 → 负样本 %d 张' % (n_pan, len(items)))
print('每角色：%s' % dict(Counter(i['char'] for i in items)))
dup = [i['file'] for i in items if i['file'] in pos_set]
print('与正样本重叠：%d（应为 0）' % len(dup))
json.dump(items, io.open('data/tmp/neg_pool.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('-> data/tmp/neg_pool.json')
