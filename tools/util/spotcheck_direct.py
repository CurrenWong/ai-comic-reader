# -*- coding: utf-8 -*-
"""直给区抽查：每个角色随机抽 30 张（未确认的），渲染 PNG。

每格显示：判定 + margin + 标签证据 + 证据强度。证据不足的格子**橙色描边**，
你只需要重点看橙框的；绿边 = 你已确认过的（本次抽样不含）。
"""
import io
import json
import os
import random
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
COLOR = {'清凝': (30, 100, 220), '老君': (200, 40, 40),
         '无限': (20, 150, 90), '玄离': (130, 60, 190)}
# 每个角色的"特征标签"（来自已确认样本的类间特异证据）；
# 阈值 = 该角色已确认样本上这个标签的 p20 分位（低于它就算"证据弱"）
CHAR_TAGS = {'清凝': ['black_hair', 'hair_ribbon'],
             '老君': ['headband', 'hair_bun', 'grey_eyes'],
             '无限': ['yellow_eyes', 'green_eyes'],
             '玄离': ['purple_eyes', 'red_eyes', 'fangs']}
OUT = 'chars/直给区抽查'
os.makedirs(OUT, exist_ok=True)
F_T = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
F_C = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_S = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)

rows = json.load(io.open('data/tmp/labeled_with_evidence.json', encoding='utf-8'))
heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
P = np.load('data/tmp/tag_prob_r224.npy').astype('float32')
tag_ids = []
TAGGER = r'D:\hf_cache\models_local\wd-eva02-large-tagger-v3'
for r in io.open(os.path.join(TAGGER, 'selected_tags.csv'),
                 encoding='utf-8').read().splitlines()[1:]:
    tag_ids.append(r.split(',')[1])
tidx = {t: i for i, t in enumerate(tag_ids)}

THR = {}
for p in PEOPLE:
    vals = []
    for r in rows:
        if r['confirmed'] == p:
            vals.append(max(float(P[hidx[r['file']], tidx[t]])
                            for t in CHAR_TAGS[p] if t in tidx))
    THR[p] = float(np.percentile(vals, 20)) if vals else 0.0
    print('  %s：支撑标签 %s 的 p20 = %.3f（已确认 %d 张）'
          % (p, '+'.join(CHAR_TAGS[p]), THR[p], len(vals)))


direct = [r for r in rows if r['margin'] >= 0.04 and not r['confirmed']]
print('直给区（未确认）%d 张，分布 %s'
      % (len(direct), dict(Counter(r['label'] for r in direct))))

random.seed(42)
summary = {}
for p in PEOPLE:
    pool = [r for r in direct if r['label'] == p]
    sel = random.sample(pool, min(30, len(pool)))
    tag, thr = '+'.join(CHAR_TAGS[p]), THR[p]
    for r in sel:
        gi = hidx[r['file']]
        r['_support'] = max(float(P[gi, tidx[t]]) for t in CHAR_TAGS[p]
                            if t in tidx)
        r['_tag'] = tag
    weak = [r for r in sel if r['_support'] < thr]
    summary[p] = {'n': len(sel), 'weak': len(weak),
                  'weak_files': [r['file'] for r in weak]}
    print('  %s：抽 %d 张，其中「%s」支撑度弱（<%.2f）的 %d 张'
          % (p, len(sel), tag, thr, len(weak)))

    # 渲染
    COLS, ROWS_N = 6, 5
    CW, CH = 200, 246
    im = Image.new('RGB', (COLS * CW, ROWS_N * CH + 62), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, COLS * CW, 40], fill=COLOR[p])
    d.text((10, 6), '直给区抽查 ｜「%s」随机 30 张（未确认，margin≥0.04）' % p,
           fill=(255, 255, 255), font=F_T)
    d.text((10, 42), '支撑标签：%s（阈值 %.2f）｜  橙框 = 证据不足，请重点看；'
           '每格下方：文件名 / margin / 支撑度' % (tag, thr),
           fill=(150, 0, 0), font=F_S)
    for k, r in enumerate(sel):
        x, y = (k % COLS) * CW, 62 + (k // COLS) * CH
        t = Image.open(H4 + r['file']).convert('RGB')
        t.thumbnail((CW - 14, 168))
        im.paste(t, (x + 7, y + 2))
        ok = r['_support'] >= thr
        col = (230, 120, 20) if not ok else (190, 190, 190)
        d.rectangle([x + 7, y + 2, x + 7 + t.width, y + 2 + t.height],
                    outline=col, width=3 if not ok else 1)
        ty = y + 172
        d.text((x + 7, ty), r['file'][:13], fill=(70, 70, 70), font=F_C)
        d.text((x + 7, ty + 16), '判定 %s' % r['label'], fill=COLOR[p], font=F_C)
        d.text((x + 62, ty + 16), 'margin %.3f' % r['margin'], fill=(90, 90, 90),
               font=F_C)
        d.text((x + 7, ty + 32), '支撑度 %.2f %s' % (r['_support'],
                                                 '' if ok else '⚠ 证据不足'),
               fill=(230, 120, 20) if not ok else (40, 110, 60), font=F_C)
    path = os.path.join(OUT, '直给抽查_%s_30张.jpg' % p)
    im.save(path, quality=92)
    print('   -> %s' % path)

json.dump(summary, io.open('data/tmp/direct_spotcheck.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n合计：抽 %d 张，证据不足 %d 张（%.0f%%）'
      % (sum(v['n'] for v in summary.values()),
         sum(v['weak'] for v in summary.values()),
         100 * sum(v['weak'] for v in summary.values())
         / sum(v['n'] for v in summary.values())))
