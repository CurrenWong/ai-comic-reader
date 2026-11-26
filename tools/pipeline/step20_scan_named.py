# -*- coding: utf-8 -*-
"""S9e 已命名人物全书扫描：用人工确认过的编号当种子，扫全部头。

用法：
  python tools/pipeline/step20_scan_named.py --name 清凝 --pids Q05,Q06 --top 24
  python tools/pipeline/step20_scan_named.py --name 老君 --pids Q01,Q04 --top 24

输出：
  data/named_<name>.json   命中（页/格/票数/理由）
  chars/named_<name>.jpg   命中拼图（确认用）
"""
import argparse
import json
import os
import re
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

import vlm  # noqa: E402
from step07_head_clusters import hair_hist, dist  # noqa: E402

GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')
# 权威来源 = data/heads_v4.jsonl（step06 产出的全库切头记录，详见 heads_source.py）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heads_source  # noqa: E402
HEADS = heads_source.resolve()

PROMPT = """第 1 张是人物 A 的头部特写，第 2 张是漫画里的另一个头部。

判断：这两张是不是同一个人（同一作品、同一画风；可能有角度、表情、明暗差异）？

只输出 JSON：
{"same": true/false, "conf": 0.0, "basis": "一两个特征说明理由"}

依据优先级：发型结构（分缝、刘海、扎法、发髻位置、鬓角）＞ 发色 ＞ 瞳色/眼型 ＞ 固定配饰。
只因为"都是深蓝长发女性"就判 true 是错的；发型结构不同要判 false。
夜景偏暗不要当成发色不同；但侧脸/背影信息不足时应判 false。"""


def quality(path):
    import numpy as np

    im = Image.open(path).convert('RGB')
    w, h = im.size
    g = np.asarray(im.convert('L'), dtype='float32')
    mean, std = float(g.mean()), float(g.std())
    ratio = max(w, h) / max(1, min(w, h))
    s = min(w * h, 90000) / 90000 * 2 + min(std, 60) / 60 * 3
    s += 1.2 if 60 <= mean <= 205 else 0
    s -= max(0.0, ratio - 1.5) * 2
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', required=True)
    ap.add_argument('--pids', default='')
    ap.add_argument('--seeds', default='', help='逗号分隔的头文件路径，优先于 --pids')
    ap.add_argument('--top', type=int, default=20)
    ap.add_argument('--thr', type=float, default=0.95)
    a = ap.parse_args()

    g = json.load(open(GRAPH, encoding='utf-8'))
    pids = [x.strip() for x in a.pids.split(',') if x.strip()]
    members = []
    for p in g['persons']:
        if p['id'] in pids:
            members += p['members']
    if a.seeds:
        seeds = [x.strip().replace('\\', '/') for x in a.seeds.split(',') if x.strip()]
        print('%s：手工指定种子 %d 张' % (a.name, len(seeds)))
    else:
        if not members:
            raise SystemExit('这些 pid 没有成员')
        seeds = sorted(set(members), key=lambda f: -quality(os.path.join(ROOT, f)))[:3]
    print('%s：来源 %s，成员 %d，取 3 张种子' % (a.name, ','.join(pids), len(members)))
    if len(seeds) < 3:
        print('注意：只有 %d 张种子，判定要求全部同意（2 票制），会明显偏严；'
              '建议给 3 张以上、且尽量同一年龄段的头图' % len(seeds))
    for s in seeds:
        print('   ', s)

    heads = []
    for line in open(HEADS, encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            h = dict(h)
            h.update({'page': r['page'], 'panel': r['panel'], 'chapter': r['chapter'],
                      'key': 'p%04d_%s_%d' % (r['page'], r['panel'], h['i'])})
            heads.append(h)

    sh = [hair_hist(s) for s in seeds]
    cand = []
    for h in heads:
        if h['file'] in members:
            continue
        try:
            d = min(dist(x, hair_hist(h['file'])) for x in sh)
        except Exception:
            continue
        cand.append((d, h))
    cand.sort(key=lambda t: t[0])
    cand = [c for c in cand if c[0] < a.thr][:a.top]

    # 已知证据页强制入候选（head_names 里标了这个名字的页）
    hn_path = os.path.join(ROOT, 'data', 'head_names.json')
    forced = []
    if os.path.exists(hn_path):
        hn = json.load(open(hn_path, encoding='utf-8'))
        alias = {'李清凝': '清凝'}
        ap_pages = {v['page'] for v in hn.values()
                    if alias.get(v['name'], v['name']) == a.name}
        seen = {h['key'] for _, h in cand}
        for h in heads:
            if h['page'] in ap_pages and h['key'] not in seen and h['file'] not in members:
                forced.append((0.0, h))
        print('  强制加入已知页候选 %d 个（页 %s）' % (len(forced), sorted(ap_pages)))
    cand = forced + cand
    print('候选 %d 个，逐个三票验证…' % len(cand))

    hits = []
    for d, h in cand:
        votes, bas = 0, []
        for s in seeds:
            try:
                txt, _ = vlm.ask_imgs([os.path.join(ROOT, s), os.path.join(ROOT, h['file'])],
                                      PROMPT, max_tokens=280, temperature=0.0, json_only=True)
                r = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
                if r.get('same') and (r.get('conf') or 0) >= 0.8:
                    votes += 1
                bas.append((r.get('conf') or 0, (r.get('basis') or '')[:30]))
            except Exception:
                bas.append((0, 'ERR'))
        if votes >= 2:
            hits.append({'page': h['page'], 'panel': h['panel'], 'key': h['key'],
                         'file': h['file'], 'votes': votes, 'basis': bas[0][1]})
            print('  ✓ p%-4d votes=%d %s' % (h['page'], votes, bas[0][1]))
        else:
            print('  · p%-4d votes=%d' % (h['page'], votes))

    pages = sorted({h['page'] for h in hits})
    json.dump({'name': a.name, 'pids': pids, 'seeds': seeds,
               'pages': pages, 'hits': hits},
              open(os.path.join(ROOT, 'data', 'named_%s.json' % a.name), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('\n%s 命中 %d 处，覆盖 %d 页' % (a.name, len(hits), len(pages)))

    if hits:
        cols, cw, chh = 6, 170, 190
        rows = (len(hits) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * cw + 10, rows * (chh + 22) + 10), (252, 251, 248))
        dr = ImageDraw.Draw(sheet)
        for i, h in enumerate(hits):
            x, y = 6 + (i % cols) * cw, 6 + (i // cols) * (chh + 22)
            fp = os.path.join(ROOT, h['file'])
            if os.path.exists(fp):
                im = Image.open(fp).convert('RGB')
                im.thumbnail((cw - 8, chh - 6))
                sheet.paste(im, (x, y))
            dr.text((x + 2, y + chh), 'p%d' % h['page'], fill=(30, 30, 30))
        out = os.path.join(ROOT, 'chars', 'named_%s.jpg' % a.name)
        sheet.save(out, quality=90)
        print('->', out, sheet.size)


if __name__ == '__main__':
    sys.exit(main())
