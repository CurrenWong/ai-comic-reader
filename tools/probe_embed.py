# -*- coding: utf-8 -*-
"""探测多模态 embedding 是否可用，并做一个小规模验证。

验证思路：拿「清凝」已知的 3 张图，去和 200 张候选图算相似度；
若同一人的图排在前列，说明图像向量能用来合并人物簇。
"""
import base64
import json
import os
import sys

import requests
from PIL import Image

KEY = os.environ['DASHSCOPE_API_KEY']
URL = 'https://dashscope.aliyuncs.com/api/v1/services/embeddings/multimodal-embedding/multimodal-embedding'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def b64(p):
    with open(p, 'rb') as f:
        return 'data:image/jpeg;base64,' + base64.b64encode(f.read()).decode()


def embed(paths, batch=1):
    """该模型 image 只接受单张，逐张请求。"""
    out = []
    for p in paths:
        r = requests.post(URL, headers={'Authorization': 'Bearer ' + KEY,
                                        'Content-Type': 'application/json'},
                          json={'model': 'multimodal-embedding-v1',
                                'input': {'contents': [{'image': b64(p)}]}},
                          timeout=60)
        if r.status_code != 200:
            print('HTTP', r.status_code, r.text[:200])
            return None
        out.append(r.json()['output']['embeddings'][0]['embedding'])
    return out


def cos(a, b):
    return sum(x * y for x, y in zip(a, b)) / (
        (sum(x * x for x in a) ** 0.5) * (sum(y * y for y in b) ** 0.5) + 1e-9)


if __name__ == '__main__':
    gal = json.load(open(os.path.join(ROOT, 'data', 'chars', 'gallery.json'), encoding='utf-8'))
    ps = [p for p in gal['persons'] if p['samples']]
    q = next(p for p in ps if p['pid'] == 'v1c02-24')   # 清凝
    qfiles = [os.path.join(ROOT, s['file']) for s in q['samples'][:1]]
    print('query', q['pid'], qfiles)

    # 随机抽 60 条各 1 张，其中含若干已知同人页（p10/p15/p17 里她出现）
    import random
    random.seed(0)
    cand = [p for p in ps if p['pid'] != q['pid']]
    random.shuffle(cand)
    cand = cand[:59] + [p for p in ps if p['pid'] in ('v1c02-01',)]
    cfiles = [(p['pid'], p['chapter'], p['samples'][0]['page'], os.path.join(ROOT, p['samples'][0]['file']))
              for p in cand if os.path.exists(os.path.join(ROOT, p['samples'][0]['file']))]

    vecs = embed(qfiles + [c[3] for c in cfiles])
    if not vecs:
        raise SystemExit('embedding 不可用')
    qv, cvs = vecs[0], vecs[1:]
    scored = sorted(((cos(qv, v), c) for v, c in zip(cvs, cfiles)), key=lambda t: -t[0])
    print('相似度 top8:')
    for s, (pid, ch, page, _) in scored[:8]:
        print('  %.3f  %-12s %-8s p%d' % (s, pid, ch[:6], page))
