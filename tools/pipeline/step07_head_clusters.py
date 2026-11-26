# -*- coding: utf-8 -*-
"""S5e 全库人头聚类（纯本地）。

修两个坑：
1. 发色只从「…发」这个结构里取（之前把衣服/眼睛颜色也算进去了）；
2. 直方图只取头顶区域（原来连背景一起算）。

输出 data/person_clusters.json
"""
import colorsys
import sys
import json
import os
import re
from collections import Counter

from PIL import Image


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

# 权威来源 = data/heads_v4.jsonl（step06 产出的全库切头记录，详见 heads_source.py）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heads_source  # noqa: E402
HEADS = heads_source.resolve()
OUT = os.path.join(ROOT, 'data', 'person_clusters.json')

COLORS = '黑|白|灰|棕|褐|金|红|橙|黄|绿|蓝|紫|粉|青|银'
HAIR_RE = re.compile(r'(?:深|浅|亮|暗)?(' + COLORS + r')(?:色)?(?:的)?(?:长|短|中长|卷|蓬松|齐|碎)?发')
STYLES = [('双马尾', 'twin'), ('单马尾', 'pony'), ('马尾', 'pony'), ('束髻', 'bun'),
          ('发髻', 'bun'), ('盘发', 'bun'), ('光头', 'bald'), ('短发', 'short'),
          ('长发', 'long'), ('胡须', 'beard'), ('络腮胡', 'beard')]
THR = 0.30


def hair_of(desc):
    d = desc or ''
    ms = HAIR_RE.findall(d)
    if ms:
        return ms[-1]
    return '-'


def style_of(desc):
    d = desc or ''
    for k, v in STYLES:
        if k in d:
            return v
    return '-'


def hair_hist(path):
    """只取头部裁图的上半部中间区域（头发所在），忽略背景。"""
    im = Image.open(os.path.join(ROOT, path)).convert('RGB')
    w, h = im.size
    box = (int(w * 0.18), int(h * 0.02), int(w * 0.82), int(h * 0.55))
    im = im.crop(box).resize((40, 40))
    hst = [0] * 12
    for px in im.getdata():
        r, g, b = px[:3]
        hh, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if v < 0.12 or (s < 0.10 and v > 0.88):
            continue
        hst[int(hh * 12) % 12] += 1
    tot = sum(hst) or 1
    return [x / tot for x in hst]


def dist(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


def main():
    rows = [json.loads(l) for l in open(HEADS, encoding='utf-8')]
    heads = []
    for r in rows:
        for h in r['heads']:
            h = dict(h)
            h['page'] = r['page']
            h['panel'] = r['panel']
            h['chapter'] = r['chapter']
            h['key'] = 'p%04d_%s_%d' % (r['page'], r['panel'], h['i'])
            h['hair'] = hair_of(h.get('desc'))
            h['style'] = style_of(h.get('desc'))
            h['hist'] = hair_hist(h['file'])
            heads.append(h)
    print('人头', len(heads), '｜ 页', len({h['page'] for h in heads}))
    print('发色分布', Counter(h['hair'] for h in heads).most_common(8))

    groups = {}
    for h in heads:
        groups.setdefault((h['hair'], h['style']), []).append(h)

    clusters = []
    for key, hs in sorted(groups.items(), key=lambda t: -len(t[1])):
        hs.sort(key=lambda h: -(h['size'][0] * h['size'][1]))
        local = []
        for h in hs:
            best, bd = None, 9.9
            for c in local:
                d = dist(h['hist'], c['hist'])
                if d < bd:
                    best, bd = c, d
            if best is not None and bd < THR:
                best['keys'].append(h['key'])
                best['pages'].add(h['page'])
                best['n'] += 1
            else:
                local.append({'key': key, 'hair': h['hair'], 'style': h['style'],
                              'rep': h['file'], 'rep_desc': h.get('desc'),
                              'hist': h['hist'], 'keys': [h['key']],
                              'pages': {h['page']}, 'n': 1})
        clusters += local

    clusters.sort(key=lambda c: -len(c['pages']))
    out = []
    for c in clusters:
        c.pop('hist', None)
        c['pages'] = sorted(c['pages'])
        out.append(c)
    json.dump({'heads': len(heads), 'clusters': len(out), 'items': out},
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    multi = [c for c in out if len(c['pages']) >= 2]
    print('分组 %d ｜ 簇 %d ｜ 跨页簇 %d' % (len(groups), len(out), len(multi)))
    print('跨页簇页数分布', Counter(min(len(c['pages']), 12) for c in multi))
    for c in out[:10]:
        print('  %2d页 %3d头 (%s,%s) %s' % (len(c['pages']), c['n'], c['hair'], c['style'],
                                            (c['rep_desc'] or '')[:40]))


if __name__ == '__main__':
    main()
