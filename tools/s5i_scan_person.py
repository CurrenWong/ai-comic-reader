# -*- coding: utf-8 -*-
"""S5i 单人全书扫描：拿一个人物当种子，把所有头过一遍，找出全部出场。

用法：
  python tools/s5i_scan_person.py --pid Q01 --top 60
输出：
  data/scan_<pid>.json      命中列表（页/格/置信度/理由）
  chars/scan_<pid>.jpg      命中拼图（人工过目）
"""
import argparse
import json
import os
import re
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import vlm  # noqa: E402
from s5e_person_clusters import hair_hist, dist  # noqa: E402

GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')
HEADS = os.path.join(ROOT, 'data', 'heads.jsonl')

PROMPT = """第 1 张是人物 A 的头部特写，第 2 张是漫画里的另一个头部。

判断：这两张是不是同一个人（同一作品、同一画风；可能有角度、表情、明暗差异）？

只输出 JSON：
{"same": true/false, "conf": 0.0, "basis": "一两个特征说明理由"}

依据优先级：发型结构（分缝、刘海、扎法、发髻位置、鬓角）＞ 发色 ＞ 瞳色/眼型 ＞ 固定配饰。
只因为"都是深蓝长发女性"就判 true 是错的；发型结构不同要判 false。
注意同一角色在夜景里可能整体偏暗，不要把亮度差当成发色不同。"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pid', default='Q01')
    ap.add_argument('--top', type=int, default=60)
    ap.add_argument('--thr', type=float, default=0.95)
    a = ap.parse_args()

    G = json.load(open(GRAPH, encoding='utf-8'))
    person = next(p for p in G['persons'] if p['id'] == a.pid)
    seed = os.path.join(ROOT, person['rep'])
    print('%s  已知 %d 章 %d 页' % (a.pid, person['n_chapters'], len(person['pages'])))
    sh = hair_hist(person['rep'])

    heads = []
    for line in open(HEADS, encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            h = dict(h)
            h['page'] = r['page']
            h['panel'] = r['panel']
            h['chapter'] = r['chapter']
            h['key'] = 'p%04d_%s_%d' % (r['page'], r['panel'], h['i'])
            heads.append(h)

    # 候选：直方图距离最小的 top N（跳过已知命中页）
    known = set(person['pages'])
    cand = []
    for h in heads:
        if h['file'] == person['rep']:
            continue
        cand.append((dist(sh, hair_hist(h['file'])), h))
    cand.sort(key=lambda t: t[0])
    cand = [c for c in cand if c[0] < a.thr]
    # 未在已知页里的优先，但已知页也保留少量做正例校验
    unknown_side = [c for c in cand if c[1]['page'] not in known]
    known_side = [c for c in cand if c[1]['page'] in known]
    picks = unknown_side[:a.top - 6] + known_side[:6]
    print('候选总数 %d（未收录 %d）｜本次验证 %d' % (len(cand), len(unknown_side), len(picks)))

    hits = []
    for d, h in picks:
        try:
            txt, _ = vlm.ask_imgs([seed, os.path.join(ROOT, h['file'])], PROMPT,
                                  max_tokens=300, temperature=0.0, json_only=True)
            r = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
        except Exception as ex:
            print('  ! %s %s' % (h['key'], str(ex)[:50]))
            continue
        same = bool(r.get('same')) and (r.get('conf') or 0) >= 0.8
        tag = 'NEW' if h['page'] not in known else 'KNOWN'
        print('  %-5s %-14s p%-4d %.2f  %s' % (tag, h['key'], h['page'],
                                               r.get('conf') or 0, (r.get('basis') or '')[:34]))
        if same:
            hits.append({'key': h['key'], 'page': h['page'], 'panel': h['panel'],
                         'chapter': h['chapter'], 'file': h['file'],
                         'conf': r.get('conf'), 'basis': r.get('basis'),
                         'was_known': h['page'] in known})

    json.dump({'pid': a.pid, 'known_pages': person['pages'], 'hits': hits},
              open(os.path.join(ROOT, 'data', 'scan_%s.json' % a.pid), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    new_pages = sorted({h['page'] for h in hits if not h['was_known']})
    old_pages = sorted({h['page'] for h in hits if h['was_known']})
    print('\n命中 %d ｜ 已收录页复核通过 %d ｜ 新发现页 %d %s'
          % (len(hits), len(old_pages), len(new_pages), new_pages[:10]))

    # 拼图
    if hits:
        cols, cw, chh = 5, 190, 210
        rows = (len(hits) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * cw + 8, rows * (chh + 26) + 8), (252, 251, 248))
        dr = ImageDraw.Draw(sheet)
        for i, h in enumerate(hits):
            x = 4 + (i % cols) * cw
            y = 4 + (i // cols) * (chh + 26)
            fp = os.path.join(ROOT, h['file'])
            if os.path.exists(fp):
                im = Image.open(fp).convert('RGB')
                im.thumbnail((cw - 10, chh - 6))
                sheet.paste(im, (x, y))
            dr.text((x, y + chh), 'p%d %s' % (h['page'], '新' if not h['was_known'] else ''),
                    fill=(20, 20, 20))
        out = os.path.join(ROOT, 'chars', 'scan_%s.jpg' % a.pid)
        sheet.save(out, quality=90)
        print('->', out, sheet.size)


if __name__ == '__main__':
    sys.exit(main())
