# -*- coding: utf-8 -*-
"""计算人头裁图的「内容框」（去掉大片纯黑边），缓存到 data/head_bbox.json。

输出：{相对路径: [x, y, w, h]}，均为 0~1 的比例。
"""
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
CACHE = 'data/head_bbox.json'


def bbox_frac(path, thr=16):
    im = Image.open(path).convert('L')
    m = im.point(lambda v: 255 if v > thr else 0)
    bb = m.getbbox()
    if not bb:
        return [0.0, 0.0, 1.0, 1.0]
    w, h = im.size
    x0, y0, x1, y1 = bb
    # 留一点边距，避免贴脸
    pad = 2
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(w, x1 + pad), min(h, y1 + pad)
    return [round(x0 / w, 4), round(y0 / h, 4),
            round((x1 - x0) / w, 4), round((y1 - y0) / h, 4)]


def main(targets):
    cache = {}
    if os.path.exists(CACHE):
        cache = json.load(open(CACHE, encoding='utf-8'))
    n = 0
    for p in targets:
        if p in cache or not os.path.exists(p):
            continue
        try:
            cache[p] = bbox_frac(p)
            n += 1
        except Exception as e:
            cache[p] = [0, 0, 1, 1]
            print('跳过', p, e)
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False)
    print('新算 %d 张，缓存共 %d 条 -> %s' % (n, len(cache), CACHE))
    return cache


if __name__ == '__main__':
    graph = json.load(open('data/person_graph3.json', encoding='utf-8'))
    files = []
    for c in graph['persons']:
        files += c.get('members', [])[:80]
        if c.get('rep'):
            files.append(c['rep'])
    main(files)
