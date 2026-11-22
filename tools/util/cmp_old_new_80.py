# -*- coding: utf-8 -*-
"""同 80 格：旧(VLM 直接框头) vs 新(YOLO+VLM 校验) 的量化对比。"""
import io
import json
import os
import statistics as st

from PIL import Image

os.chdir(r'D:\Project\AI_comic_reader')

lo, hi = 15, 34


def in_range(page):
    return lo <= int(page) <= hi


def stats(path, key_heads='heads'):
    n, bl, ar, panels0 = 0, [], [], 0
    seen = set()
    for line in io.open(path, encoding='utf-8'):
        r = json.loads(line)
        if not in_range(r['page']):
            continue
        seen.add(r['key'] if 'key' in r else (r['page'], r['panel']))
        hs = r[key_heads]
        if not hs:
            panels0 += 1
        for h in hs:
            p = h['file']
            if not os.path.exists(p):
                continue
            w, hh = h['size']
            g = Image.open(p).convert('L').resize((40, 40))
            px = list(g.getdata())
            n += 1
            bl.append(100.0 * sum(1 for v in px if v < 18) / len(px))
            ar.append(max(w, hh) / max(1.0, min(w, hh)))
    return n, (st.mean(bl) if bl else 0), (st.median(ar) if ar else 0), panels0, len(seen)


for tag, p in (('旧 VLM 直接框头', 'data/heads.jsonl'),
               ('新 YOLO+VLM 校验', 'data/tmp/heads_v4.jsonl')):
    n, b, a, p0, pn = stats(p)
    print('%-18s 头 %3d  平均黑 %5.1f%%  宽高中位 %.2f  空格 %d/%d'
          % (tag, n, b, a, p0, pn))
