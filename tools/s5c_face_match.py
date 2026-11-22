# -*- coding: utf-8 -*-
"""S5c 以头找头：给定一张头部种子图，在同批人头里找同一个人。

两段式（省钱）：
1. 粗筛：按发色词 + 颜色直方图距离，取前 N 个候选；
2. 精判：把「种子 + 候选」两张图一起给模型，问是不是同一个人。

用法：
  python tools/s5c_face_match.py --seed p0019_3_1 --top 12
  python tools/s5c_face_match.py --seed-file chars/heads/p0019_3_1.jpg --top 12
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
COLORS = ['黑', '白', '灰', '棕', '褐', '金', '红', '橙', '黄', '绿', '蓝', '紫', '粉', '青', '银']

PROMPT = """第 1 张是人物 A 的头部特写，第 2 张是漫画里的另一个头部。

判断：这两张是不是**同一个人**（同一部作品、同一画风，可能有角度、表情、光照差异）？

只输出 JSON：
{"same": true/false, "conf": 0.0, "basis": "就一两个特征说明理由"}

判断依据优先级：发型（分缝、刘海、扎法）＞ 发色 ＞ 瞳色/眼型 ＞ 明显配饰。
不要因为「都是黑发女性」「都是配角画风」就判同一人。"""


def hijack(path):
    """头部区域的 HSV 直方图（去掉背景白/黑）。"""
    im = Image.open(os.path.join(ROOT, path)).convert('RGB').resize((64, 64))
    h = [0] * 12
    for r, g, b in im.getdata():
        hh, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if v < 0.15 or (s < 0.08 and v > 0.9):
            continue
        h[int(hh * 12) % 12] += 1
    tot = sum(h) or 1
    return [x / tot for x in h]


def dist(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))


def colors_of(text):
    return {c for c in COLORS if c in (text or '')}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', help='key，如 p0019_3_1')
    ap.add_argument('--seed-file')
    ap.add_argument('--top', type=int, default=12)
    ap.add_argument('--batch', type=int, default=4)
    a = ap.parse_args()

    rows = [json.loads(l) for l in open(HEADS, encoding='utf-8')]
    heads = []
    for r in rows:
        for h in r['heads']:
            h['key'] = 'p%04d_%s_%d' % (r['page'], r['panel'], h['i'])
            h['page'] = r['page']
            h['panel'] = r['panel']
            h['chapter'] = r['chapter']
            heads.append(h)

    if a.seed_file:
        seed = next(h for h in heads if h['file'] == a.seed_file.replace('\\', '/'))
    else:
        seed = next(h for h in heads if h['key'].endswith(a.seed))
    print('seed %s p%d 格%s  %s' % (seed['key'], seed.get('page', 0), seed.get('panel', ''),
                                    (seed.get('desc') or '')[:40]))
    sc = colors_of(seed.get('desc'))
    sh = hijack(seed['file'])

    cand = []
    for h in heads:
        if h['key'] == seed['key']:
            continue
        hc = colors_of(h.get('desc'))
        cscore = 1.0 if (sc & hc) else 0.0
        cand.append((cscore, -dist(sh, hijack(h['file'])), h))
    cand.sort(key=lambda t: (-t[0], -t[1]))
    top = cand[:a.top]

    hits = []
    for cscore, hdist, h in top:
        txt, u = vlm.ask_imgs([os.path.join(ROOT, seed['file']), os.path.join(ROOT, h['file'])],
                              PROMPT, max_tokens=300, temperature=0.0, json_only=True)
        try:
            d = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
        except Exception:
            print('  %-14s 解析失败' % h['key'])
            continue
        same = bool(d.get('same'))
        print('  %-14s p%-4s same=%-5s conf=%.2f  %s' % (
            h['key'], h.get('page', '-'), same, d.get('conf') or 0, (d.get('basis') or '')[:36]))
        if same and (d.get('conf') or 0) >= 0.5:
            hits.append({'key': h['key'], 'page': h.get('page'), 'file': h['file'],
                         'conf': d.get('conf'), 'basis': d.get('basis')})

    print('\n判为同一人 %d / %d 个候选' % (len(hits), len(top)))
    for h in hits:
        print('   p%d %s  conf=%.2f  %s' % (h['page'], h['key'], h['conf'] or 0, h['basis'][:40]))
    json.dump({'seed': seed, 'hits': hits}, open(os.path.join(ROOT, 'data', 'face_match.json'), 'w',
                                                 encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    sys.exit(main())
