# -*- coding: utf-8 -*-
"""把逐章摘要汇总成概览（按卷）。"""
import glob
import os
import re
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

CH = os.path.join(ROOT, 'chapters')


def parse(f):
    txt = open(f, encoding='utf-8').read()
    head = re.search(r'^# (.+?)（卷 (\d+)，(p\d+)–(p\d+)）', txt, re.M)
    one = re.search(r'## 本章一句话\s*\n+(.+?)\n', txt, re.S)
    sus = re.search(r'## 存疑\s*\n+(.*?)(?=\n## |\Z)', txt, re.S)
    n_sus = len([l for l in (sus.group(1).splitlines() if sus else []) if l.strip().startswith('p')])
    return {
        'file': os.path.basename(f),
        'chapter': head.group(1) if head else os.path.basename(f),
        'vol': int(head.group(2)) if head else 0,
        'p0': int(head.group(3)[1:]) if head else 0,
        'p1': int(head.group(4)[1:]) if head else 0,
        'one': ' '.join(one.group(1).split()) if one else '',
        'sus': n_sus,
    }


def main():
    vol = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    rows = [parse(f) for f in glob.glob(os.path.join(CH, 'v%d-*.md' % vol))]
    rows = [r for r in rows if r['vol'] == vol]
    rows.sort(key=lambda r: r['p0'])

    cn = '一二三四'
    out = ['# 卷%s · 机器速读（%d 章）' % (cn[vol - 1], len(rows)), '',
           '> OCR + 视觉结构化自动生成，未经人工校订；人物名多为 unknown_N + 外观描述。', '',
           '| 章 | 页 | 一句话 |', '|---|---|---|']
    for r in rows:
        out.append('| %s | p%d–p%d | %s |' % (r['chapter'], r['p0'], r['p1'], r['one']))

    out += ['', '## 存疑统计', '',
            '| 章 | 存疑条数 |', '|---|---|']
    for r in rows:
        out.append('| %s | %d |' % (r['chapter'], r['sus']))

    path = os.path.join(CH, '卷%s-概览.md' % cn[vol - 1])
    open(path, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print('->', path, len(rows), '章；存疑合计', sum(r['sus'] for r in rows))


if __name__ == '__main__':
    main()
