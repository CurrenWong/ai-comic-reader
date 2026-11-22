# -*- coding: utf-8 -*-
"""给图鉴条目命名 / 改名 / 合并。

用法：
  python tools/util/name_person.py --pid v1c02-15 --name 清凝
  python tools/util/name_person.py --list --min-pages 4      # 列出待命名条目
  python tools/util/name_person.py --pid v1c02-15 --note 主角

做的事：
1. 写 data/chars/renames.json（pid → 名字），这是持久映射，不会被重跑冲掉；
2. 更新 data/chars/gallery.json 该条目的 name/status；
3. 若人物卡里没有这个名字，按该条目外观描述新建一张卡（conf 0.4，待校正），
   并把参考图路径挂到卡上——这样以后换更好的再识别方案，可以直接用这些图。
"""
import argparse
import json
import os
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

GAL = os.path.join(ROOT, 'data', 'chars', 'gallery.json')
RENAMES = os.path.join(ROOT, 'data', 'chars', 'renames.json')
ROSTER = os.path.join(ROOT, 'data', 'chars', 'roster.json')


def load(p, default):
    if os.path.exists(p):
        return json.load(open(p, encoding='utf-8'))
    return default


def slug(name):
    return 'u_' + ''.join('%04x' % ord(c) for c in name)[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pid')
    ap.add_argument('--name')
    ap.add_argument('--note', default='')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--min-pages', type=int, default=4)
    a = ap.parse_args()

    gal = load(GAL, {'persons': []})
    persons = gal['persons']

    if a.list:
        cand = [p for p in persons if not p['name'] and len(p['pages']) >= a.min_pages]
        cand.sort(key=lambda p: (-len(p['pages']), -p['n']))
        print('待命名 %d 条（≥%d 页）：' % (len(cand), a.min_pages))
        for p in cand[:40]:
            print('  %-12s %-4s %2d 页 / %2d 次  %s' % (
                p['pid'], p['chapter'][:6], len(p['pages']), p['n'], p['appearance'][:42]))
        return

    if not a.pid or not a.name:
        raise SystemExit('需要 --pid 和 --name')

    target = next((p for p in persons if p['pid'] == a.pid), None)
    if not target:
        raise SystemExit('没有这个 pid：%s' % a.pid)

    renames = load(RENAMES, {})
    renames[a.pid] = a.name
    json.dump(renames, open(RENAMES, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    target['name'] = a.name
    target['status'] = 'named'
    if a.note:
        target['note'] = a.note
    json.dump(gal, open(GAL, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # 人物卡：没有就新建一张
    roster = load(ROSTER, {'chars': []})
    hit = next((c for c in roster['chars'] if c['name'] == a.name), None)
    refs = [s['file'] for s in target.get('samples') or []]
    if hit:
        hit.setdefault('refs', [])
        for r in refs:
            if r not in hit['refs']:
                hit['refs'].append(r)
        hit['refs'] = hit['refs'][-12:]
        print('已更新人物卡「%s」的参考图（%d 张）' % (a.name, len(hit['refs'])))
    else:
        roster['chars'].append({
            'id': slug(a.name), 'name': a.name, 'alias': [],
            'species': '待确认',
            'anchor': {'hair': None, 'eyes': None, 'marks': [], 'palette': [], 'build': None},
            'desc': a.note or ('由图鉴 %s 命名；外观：%s' % (a.pid, target['appearance'])),
            'rel': [], 'source': 'gallery', 'conf': 0.4, 'in_book': True,
            'need_anchor': True, 'refs': refs[:12],
            'first_seen': {'vol': target['vol'], 'ch': target['chapter'],
                           'page': target['pages'][0]},
        })
        print('已新建人物卡「%s」（conf 0.4，锚点待补）' % a.name)
    json.dump(roster, open(ROSTER, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print('图鉴 %s → %s ｜ %d 页 ｜ 参考图 %d 张'
          % (a.pid, a.name, len(target['pages']), len(refs)))


if __name__ == '__main__':
    sys.exit(main())
