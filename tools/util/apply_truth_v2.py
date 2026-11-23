# -*- coding: utf-8 -*-
"""把「真值表v2核对.html」导出的确认结果写成最终真值表。

用法：
  python tools/util/apply_truth_v2.py --file chars/真值表v2确认.json [--dry]
输出：
  data/truth_final.json     人物 → 头图列表（含页码、分数）
  chars/真值表v2.md         更新为最终版（人物/张数/页数/页码）
"""
import argparse
import io
import json
import os
import shutil
import sys
import time
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

PEOPLE = ['清凝', '老君', '无限', '玄离']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--file', default='chars/真值表v2确认.json')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if not os.path.exists(a.file):
        raise SystemExit('没找到 %s：在核对页点「导出确认结果」→「下载 JSON」' % a.file)
    res = json.load(open(a.file, encoding='utf-8'))
    assign = res.get('assign') or {}

    page_of, desc_of = {}, {}
    for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            page_of[h['file']] = int(r['page'])
            desc_of[h['file']] = h.get('desc') or ''

    per = defaultdict(list)
    for f, p in assign.items():
        per[p].append(f)

    print('确认结果：')
    total = 0
    for p in PEOPLE:
        fs = sorted(per.get(p, []))
        pg = sorted({page_of.get(f) for f in fs if f in page_of})
        total += len(fs)
        print('  %-4s %4d 张 / %3d 页  p%d–p%d'
              % (p, len(fs), len(pg), pg[0], pg[-1]) if pg else '  %-4s 0 张' % p)
    print('  合计 %d 张' % total)

    if a.dry:
        print('\n（--dry，未写入）')
        return

    final = {'person': {}, 'built': time.strftime('%Y-%m-%d %H:%M:%S')}
    for p in PEOPLE:
        fs = sorted(per.get(p, []))
        pg = sorted({page_of.get(f) for f in fs if f in page_of})
        final['person'][p] = {
            'files': fs,
            'n': len(fs),
            'pages': pg,
            'page_count': len(pg),
        }
    bak = 'data/truth_final.json.bak-' + time.strftime('%Y%m%d-%H%M%S')
    if os.path.exists('data/truth_final.json'):
        shutil.copy2('data/truth_final.json', bak)
    json.dump(final, open('data/truth_final.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    L = ['# 真值表 v2（最终，人工确认）', '',
         '> 生成时间 %s' % final['built'], '',
         '| 人物 | 头图 | 页数 | 页码范围 |', '|---|---|---|---|']
    for p in PEOPLE:
        d = final['person'][p]
        rng = ('p%d–p%d' % (d['pages'][0], d['pages'][-1])) if d['pages'] else '—'
        L.append('| %s | %d | %d | %s |' % (p, d['n'], d['page_count'], rng))
    L += ['', '## 各人物页码', '']
    for p in PEOPLE:
        d = final['person'][p]
        L.append('### %s（%d 张 / %d 页）' % (p, d['n'], d['page_count']))
        L.append('')
        L.append(' '.join('p%d' % x for x in d['pages']))
        L.append('')
    io.open('chars/真值表v2.md', 'w', encoding='utf-8').write('\n'.join(L))
    print('\n已写入 data/truth_final.json（备份 %s）' % bak)
    print('并更新 chars/真值表v2.md')


if __name__ == '__main__':
    main()
