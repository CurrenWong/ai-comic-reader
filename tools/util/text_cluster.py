# -*- coding: utf-8 -*-
"""原型 A：用「人物外观文本」做聚类（0 API）。

输入：data/pages.vlm.jsonl 里每个 panel 的 chars[].appearance
做法：
  1. 抽属性（发色 / 发型 / 耳形 / 瞳色 / 服饰 / 配饰）+ 字符 n-gram
  2. TF-IDF 加权，余弦相似度，贪心聚类
  3. 输出簇：页数、代表描述、命中页
评估：对已知 5 人算召回（该人页面里有多少落在同一簇）
"""
import io
import json
import math
import os
import re
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')

idx = {e['file']: (e['page'], e['chapter']) for e in
       json.load(open('data/index.json', encoding='utf-8'))['entries']}

HAIR_COLORS = ['黑', '棕', '褐', '金', '银', '白', '灰', '蓝', '绿', '红', '紫', '粉', '橙', '青']
STYLES = ['短发', '长发', '中长发', '卷发', '直发', '马尾', '双马尾', '髻', '发髻', '刘海',
          '光头', '寸头', '盘发', '披肩']
MARKS = ['尖耳', '兽耳', '猫耳', '耳环', '耳饰', '红绳', '颈圈', '项链', '绷带', '发带',
         '斗笠', '帽子', '眼镜', '面具', '胡须', '络腮胡', '纹身', '铠甲', '长袍', '袈裟',
         '围裙', '斗篷', '披风']


def feats(text):
    t = (text or '').strip()
    f = Counter()
    for c in HAIR_COLORS:
        if c in t:
            f['hair:' + c] += 1
    for s in STYLES:
        if s in t:
            f['style:' + s] += 1
    for m in MARKS:
        if m in t:
            f['mark:' + m] += 1
    # 字符 n-gram（2/3 字）覆盖服饰、表情等未列出的特征
    for n in (2, 3):
        for i in range(len(t) - n + 1):
            g = t[i:i + n]
            if not re.search(r'[，。、；：！？\s]', g):
                f['g:' + g] += 1
    return f


def main():
    items = []
    for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
        r = json.loads(line)
        pg, ch = idx.get(r['file'], (None, ''))
        for pn in r.get('vlm', {}).get('panels', []) or []:
            for c in pn.get('chars') or []:
                ap = (c.get('appearance') or '').strip()
                if len(ap) < 6:
                    continue
                items.append({'page': pg, 'chapter': ch, 'panel': pn.get('id'),
                              'name': c.get('name'), 'text': ap, 'f': feats(ap)})
    print('外观条目 %d' % len(items))

    # IDF
    df = Counter()
    for it in items:
        for k in it['f']:
            df[k] += 1
    N = len(items)

    def vec(it):
        v = {}
        for k, c in it['f'].items():
            idf = math.log(N / (1 + df[k])) + 1
            v[k] = (1 + math.log(c)) * idf
        n = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {k: x / n for k, x in v.items()}

    for it in items:
        it['v'] = vec(it)

    def cos(a, b):
        if len(a) > len(b):
            a, b = b, a
        return sum(x * b.get(k, 0.0) for k, x in a.items())

    # 贪心聚类
    clusters = []
    THR = 0.42
    for it in items:
        best, bi = 0.0, -1
        for i, c in enumerate(clusters):
            s = cos(it['v'], c['center'])
            if s > best:
                best, bi = s, i
        if best >= THR:
            c = clusters[bi]
            c['members'].append(it)
            # 更新中心（先做简单平均，再归一）
            for k, x in it['v'].items():
                c['center'][k] = c['center'].get(k, 0.0) + x
            n = math.sqrt(sum(x * x for x in c['center'].values())) or 1.0
            for k in list(c['center']):
                c['center'][k] /= n
        else:
            clusters.append({'center': dict(it['v']), 'members': [it]})

    clusters.sort(key=lambda c: -len({m['page'] for m in c['members']}))
    print('得到簇 %d 个（阈值 %.2f）' % (len(clusters), THR))

    print('\n前 12 个簇：')
    for c in clusters[:12]:
        pages = {m['page'] for m in c['members']}
        rep = Counter(m['text'] for m in c['members']).most_common(1)[0][0]
        print('  %2d 条 / %3d 页  %s' % (len(c['members']), len(pages), rep[:48]))

    # 评估：已知人物的页面是否集中
    gold = {'玄离': (lambda s: '尖耳' in s and '紫' in s),
            '清凝': (lambda s: ('双' in s and '髻' in s) or ('短发' in s and '圆眼' in s)),
            '老君': (lambda s: '蓝' in s and '长发' in s)}
    print('\n已知人物评估（该人页面上落在最大簇的比例）：')
    for name, f in gold.items():
        pages = {it['page'] for it in items if f(it['text'])}
        if not pages:
            continue
        for c in clusters[:6]:
            cp = {m['page'] for m in c['members']}
            inter = pages & cp
            if inter:
                print('  %-3s 共 %3d 页；簇(%3d页) 命中 %3d 页，%%%.0f'
                      % (name, len(pages), len(cp), len(inter),
                         100.0 * len(inter) / len(pages)))
                break

    # 落盘
    out = []
    for i, c in enumerate(clusters, 1):
        out.append({'id': 'T%02d' % i,
                    'pages': sorted({m['page'] for m in c['members']}),
                    'n': len(c['members']),
                    'samples': [t for t, _ in Counter(m['text'] for m in c['members']).most_common(3)]})
    json.dump(out, open('data/tmp/text_clusters.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('\n-> data/tmp/text_clusters.json（%d 簇）' % len(out))


if __name__ == '__main__':
    main()
