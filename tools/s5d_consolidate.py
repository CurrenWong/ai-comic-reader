# -*- coding: utf-8 -*-
"""S5d 同人合并：把「一个人被编成多个簇」的问题按人头解决。

流程：
1. 按外观描述分桶（发色 + 发型关键词）——只是粗分，不决定归属；
2. 桶内用「代表头 vs 成员头」两两验证（模型判同人）；
3. 并查集合并；同页出现的两个头绝不合并（强约束）；
4. 输出 data/persons.json：人物 → 出现页 → 代表头。

用法：
  python tools/s5d_consolidate.py --max-calls 120
"""
import argparse
import colorsys
import json
import os
import re
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import vlm  # noqa: E402

HEADS = os.path.join(ROOT, 'data', 'heads.jsonl')
OUT = os.path.join(ROOT, 'data', 'persons.json')

COLORS = ['黑', '白', '灰', '棕', '褐', '金', '红', '橙', '黄', '绿', '蓝', '紫', '粉', '青', '银']
STYLES = [('双马尾', 'twin'), ('单马尾', 'pony'), ('马尾', 'pony'), ('束髻', 'bun'),
          ('发髻', 'bun'), ('盘发', 'bun'), ('短发', 'short'), ('长发', 'long'),
          ('光头', 'bald'), ('胡须', 'beard'), ('络腮胡', 'beard')]

PROMPT = """第 1 张是人物 A 的头部特写，第 2 张是漫画里的另一个头部。

判断：这两张是不是同一个人（同一部作品、同一画风，可能有角度、表情、光照差异）？

只输出 JSON：
{"same": true/false, "conf": 0.0, "basis": "一两个特征说明理由"}

判断优先级：发型结构（分缝、刘海、扎法、鬓角）＞ 发色 ＞ 眼神/瞳色 ＞ 明显配饰。
不要因为「都是黑发男性」「都是路人画风」就判同一人；气质相近但发型结构不同的，判 false。"""


def hist(path):
    im = Image.open(os.path.join(ROOT, path)).convert('RGB').resize((64, 64))
    h = [0] * 12
    for r, g, b in im.get_flattened_data() if hasattr(im, 'get_flattened_data') else im.getdata():
        hh, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if v < 0.15 or (s < 0.08 and v > 0.9):
            continue
        h[int(hh * 12) % 12] += 1
    tot = sum(h) or 1
    return [x / tot for x in h]


def bucket_of(desc):
    d = desc or ''
    cs = [c for c in COLORS if c in d]
    st = ''
    for k, v in STYLES:
        if k in d:
            st = v
            break
    return (cs[0] if cs else '-', st or '-')


class UF:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--max-calls', type=int, default=120)
    ap.add_argument('--per-bucket', type=int, default=8)
    a = ap.parse_args()

    rows = [json.loads(l) for l in open(HEADS, encoding='utf-8')]
    heads = []
    for r in rows:
        for h in r['heads']:
            h = dict(h)
            h['page'] = r['page']
            h['panel'] = r['panel']
            h['chapter'] = r['chapter']
            h['key'] = 'p%04d_%s_%d' % (r['page'], r['panel'], h['i'])
            heads.append(h)
    print('人头总数', len(heads))

    buckets = {}
    for h in heads:
        buckets.setdefault(bucket_of(h.get('desc')), []).append(h)
    buckets = {k: v for k, v in buckets.items() if len(v) > 1}
    print('可用桶', {k: len(v) for k, v in sorted(buckets.items(), key=lambda t: -len(t[1]))[:8]})

    uf = UF()
    calls = 0
    for k, hs in sorted(buckets.items(), key=lambda t: -len(t[1])):
        hs.sort(key=lambda h: -(h['size'][0] * h['size'][1]))
        rep = hs[0]
        for h in hs[1:a.per_bucket + 1]:
            if calls >= a.max_calls:
                break
            if h['page'] == rep['page'] and h['panel'] == rep['panel']:
                continue
            txt, _ = vlm.ask_imgs([os.path.join(ROOT, rep['file']), os.path.join(ROOT, h['file'])],
                                  PROMPT, max_tokens=300, temperature=0.0, json_only=True)
            calls += 1
            try:
                d = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
            except Exception:
                continue
            if d.get('same') and (d.get('conf') or 0) >= 0.8:
                # 同页不同格也不能并（可能是两个人同框）
                if h['page'] != rep['page']:
                    uf.union(rep['key'], h['key'])
                    print('  + %s ≡ %s (%.2f)' % (rep['key'], h['key'], d['conf']))
        if calls >= a.max_calls:
            print('达到调用上限，提前结束')
            break

    groups = {}
    for h in heads:
        groups.setdefault(uf.find(h['key']), []).append(h)
    persons = []
    for root, hs in groups.items():
        if len(hs) < 2:
            continue
        hs.sort(key=lambda h: -(h['size'][0] * h['size'][1]))
        persons.append({
            'key': root, 'n': len(hs),
            'pages': sorted({h['page'] for h in hs}),
            'chapters': sorted({h['chapter'] for h in hs}),
            'rep': hs[0]['file'], 'rep_desc': hs[0].get('desc'),
            'heads': [h['key'] for h in hs],
            'files': [h['file'] for h in hs[:12]],
        })
    persons.sort(key=lambda p: -len(p['pages']))
    json.dump({'calls': calls, 'persons': persons}, open(OUT, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    print('\n调用 %d 次；合并出 %d 个人物（≥2 个头）' % (calls, len(persons)))
    for p in persons[:10]:
        print('  %-2d 头 / %d 页 %s  %s' % (p['n'], len(p['pages']), p['pages'][:8],
                                           (p['rep_desc'] or '')[:34]))


if __name__ == '__main__':
    sys.exit(main())
