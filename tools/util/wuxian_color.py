# -*- coding: utf-8 -*-
"""按用户规则补无限（p705/p809/p523），并统计无限/老君的发色特征。"""
import io
import json
import os

import numpy as np
from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

# 1) 定位这三张
TARGET = {705: 'p705', 809: 'p809', 523: 'p523'}
picks = []
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    pg = int(r['page'])
    if pg not in TARGET:
        continue
    for h in r['heads']:
        d = h.get('desc') or ''
        if pg == 705 and '蓝黑色' in d and '交领' in d:
            picks.append(h['file'])
        elif pg == 809 and '蓝灰色' in d and '交领' in d:
            picks.append(h['file'])
        elif pg == 523 and '蓝黑色' in d and '浅色衣领' in d:
            picks.append(h['file'])
print('命中 3 张：', [os.path.basename(f) for f in picks])

names = json.load(open('data/names_k.json', encoding='utf-8'))
wx = names.setdefault('无限', {'clusters': [], 'files': [], 'exclude': []})
for f in picks:
    if f not in wx['files']:
        wx['files'].append(f)
json.dump(names, open('data/names_k.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('无限现有 %d 张' % len(wx['files']))

# 2) 统计发色：取头部上半区，剔除黑白像素后的中位色
def hair_color(path):
    im = Image.open(path).convert('RGB').resize((48, 48))
    a = np.array(im).astype(float)
    top = a[:24]                       # 上半区≈头发
    m = (top.sum(axis=2) > 120) & (top.max(axis=2) - top.min(axis=2) > 18)  # 有彩色且不暗
    if m.sum() < 30:
        m = top.sum(axis=2) > 120
    if m.sum() < 10:
        return None
    med = np.median(top[m], axis=0)
    return med


def agg(files, label):
    vals = [hair_color(f) for f in files if os.path.exists(f)]
    vals = [v for v in vals if v is not None]
    if not vals:
        print(label, '无可用样本')
        return
    arr = np.array(vals)
    med = np.median(arr, axis=0)
    r, g, b = med
    mx, mn = max(med), min(med)
    hue = '?'
    if mx - mn > 12:
        if mx == r:
            hue = '红' if g > b else '品红'
        elif mx == g:
            hue = '黄绿' if r > b else '青绿'
        else:
            hue = '蓝' if r < g else '紫'
    print('%s：%d 张  发色中位 RGB(%d,%d,%d) → %s系  饱和度%.0f%%'
          % (label, len(vals), r, g, b, hue,
             100 * (mx - mn) / max(1, mx)))


pf = json.load(open('data/names_k_files.json', encoding='utf-8'))
pf['无限'] = list(dict.fromkeys(pf.get('无限', []) + picks))
json.dump(pf, open('data/names_k_files.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

agg(pf.get('老君', []), '老君')
agg(pf.get('无限', []), '无限')
agg(pf.get('玄离', []), '玄离')
agg(pf.get('清凝', []), '清凝')
