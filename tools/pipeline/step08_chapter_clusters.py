# -*- coding: utf-8 -*-
"""S5 人物聚类（v1，属性词加权 Jaccard）

输入 data/panels.jsonl 的外观描述文本
输出 data/clusters.json，并就地替换 chapters/*.md 里的「出场人物」表

设计：把自由文本压成属性集合（发色/发型/服装/配饰/年龄性别），
加权后算相似度。比整句字符串相似度稳得多——同一人的描述措辞每页都在变。
"""
import argparse
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
OUT = os.path.join(ROOT, 'data', 'clusters.json')

COLORS = ['黑', '白', '灰', '棕', '褐', '金', '红', '橙', '黄', '绿', '蓝', '紫', '粉', '青', '银']
HAIR_STYLE = ['双马尾', '马尾', '束髻', '高髻', '盘髻', '齐刘海', '刘海', '短发', '中长发', '长发',
              '卷发', '束发', '光头', '秃', '络腮胡', '胡须', '须', '鬓']
GARMENT = ['甲胄', '铠甲', '长袍', '道袍', '围裙', '外衫', '上衣', '无袖', '赤脚', '护腕',
           '护具', '腰系', '肩甲', '交领', '短打', '斗篷', '披风']
ACC = ['耳环', '耳饰', '眼镜', '烟斗', '火把', '短刀', '长刀', '布袋', '木棍', '面具', '发绳', '发饰']
WHO = ['老者', '老人', '少女', '少年', '男子', '女子', '小孩', '女童', '男性', '女性', '猫', '兽']
W = {'hair': 3.0, 'who': 2.0, 'garment': 1.5, 'acc': 1.5}


def attrs(text):
    t = text or ''
    a = set()
    # 发色：出现在“发”附近的颜色
    for m in re.finditer(r'(黑|白|灰|棕|褐|金|红|橙|黄|绿|蓝|紫|粉|青|银)(?:色)?(?:的)?(?:短|长|中长|卷)?发', t):
        a.add('hair:%s' % m.group(1))
    for m in re.finditer(r'(黑|白|灰|棕|褐|金|红|橙|黄|绿|蓝|紫|粉|青|银)发', t):
        a.add('hair:%s' % m.group(1))
    for s in HAIR_STYLE:
        if s in t:
            a.add('style:%s' % s)
    for g in GARMENT:
        if g in t:
            a.add('gar:%s' % g)
    for x in ACC:
        if x in t:
            a.add('acc:%s' % x)
    for w in WHO:
        if w in t:
            a.add('who:%s' % w)
    return a


def weight(item):
    k = item.split(':')[0]
    return W.get({'hair': 'hair', 'style': 'hair', 'gar': 'garment',
                  'acc': 'acc', 'who': 'who'}.get(k, 'garment'), 1.0)


def sim(a, b):
    if not a or not b:
        return 0.0
    inter = a & b
    if not inter:
        return 0.0
    # 发色冲突（一黑一白）直接判否
    ha = {x for x in a if x.startswith('hair:')}
    hb = {x for x in b if x.startswith('hair:')}
    if ha and hb and not (ha & hb):
        return 0.0
    num = sum(weight(x) for x in inter)
    den = sum(weight(x) for x in (a | b))
    return num / den if den else 0.0


def collect_rows(chapter):
    rows = [json.loads(l) for l in open(PANELS, encoding='utf-8')]
    return [r for r in rows if chapter in r['chapter']]


def cluster(items, thr=0.45):
    """items: [(page, name, appearance)]"""
    cls = []
    for page, name, ap in items:
        key = attrs(ap) or attrs(name)
        best, bs = None, 0.0
        for c in cls:
            s = sim(key, c['attrs'])
            if s > bs:
                best, bs = c, s
        if best is not None and bs >= thr:
            best['pages'].add(page)
            best['n'] += 1
            best['attrs'] |= key
            if name and not name.startswith('unknown'):
                best['real'] = best.get('real') or name
        else:
            cls.append({'attrs': set(key), 'pages': {page}, 'n': 1,
                        'rep': ap or name,
                        'real': name if name and not name.startswith('unknown') else None})
    cls.sort(key=lambda c: (-len(c['pages']), -c['n']))
    return cls


def table(cls, limit=18):
    lines = ['## 出场人物（属性聚类，跨页合并）', '',
             '| 簇 | 出现页 | 格数 | 外观 | 关键属性 |', '|---|---|---|---|---|']
    for i, c in enumerate(cls[:limit], 1):
        pages = sorted(c['pages'])
        tag = c.get('real') or ('U%02d' % i)
        span = ('p%d–p%d' % (pages[0], pages[-1])) if len(pages) > 1 else 'p%d' % pages[0]
        rep = c['rep'][:46] + ('…' if len(c['rep']) > 46 else '')
        ks = '、'.join(sorted(x.split(':', 1)[1] for x in c['attrs']))[:52]
        lines.append('| %s | %s | %d | %s | %s |' % (tag, span, c['n'], rep.replace('|', '/'), ks))
    if len(cls) > limit:
        lines.append('')
        lines.append('（其余 %d 个簇为单格群像或路人，已省略）' % (len(cls) - limit))
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter', required=True)
    ap.add_argument('--thr', type=float, default=0.45)
    a = ap.parse_args()

    rows = collect_rows(a.chapter)
    if not rows:
        raise SystemExit('没有该章数据')
    items = []
    for r in rows:
        for pn in r['panels']:
            for c in pn.get('chars') or []:
                items.append((r['page'], (c.get('name') or '').strip(),
                              (c.get('appearance') or '').strip()))
    cls = cluster(items, a.thr)

    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump([{'pages': sorted(c['pages']), 'n': c['n'], 'real': c.get('real'),
                    'rep': c['rep'], 'attrs': sorted(c['attrs'])} for c in cls],
                  f, ensure_ascii=False, indent=1)

    # 回写 md
    slug = re.sub(r'[\\/:*?"<>|\s]+', '', rows[0]['chapter'])[:20]
    md = os.path.join(ROOT, 'chapters', 'v%d-%s.md' % (rows[0]['vol'], slug))
    if os.path.exists(md):
        body = open(md, encoding='utf-8').read()
        cut = body.find('## 出场人物')
        if cut > 0:
            body = body[:cut]
        open(md, 'w', encoding='utf-8').write(body.rstrip() + '\n\n' + table(cls) + '\n')

    print('条目 %d → 簇 %d（阈值 %.2f）' % (len(items), len(cls), a.thr))
    for i, c in enumerate(cls[:12], 1):
        print('  %-5s pages=%-12s n=%-2d %s' % (c.get('real') or 'U%02d' % i,
                                                ','.join(map(str, sorted(c['pages']))), c['n'],
                                                c['rep'][:38]))
    print('->', md)


if __name__ == '__main__':
    sys.exit(main())
