# -*- coding: utf-8 -*-
"""S8 人物图鉴：把每个角色（含 unknown）的参考图存下来，名字留空待补。

设计要点：
- 条目单位 = 「章内人物簇」，因为跨章合并还不可靠；每条带 pid，可被人工命名。
- 参考图取该簇出现过的「格」，不是人物框——模型给不了精确人物框，
  存格图已足够辨认，且页/格坐标可回溯。
- 命名走 data/chars/renames.json：{pid: 名字}，重跑后名字自动生效，历史不清空。

产物：
  chars/gallery/<pid>/p0007_2.jpg     参考图（gitignore）
  data/chars/gallery.json             图鉴索引（入库）
"""
import importlib
import json
import os
import sys
from collections import defaultdict

from PIL import Image


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

import step08_chapter_clusters as C  # noqa: E402

PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
ROSTER = os.path.join(ROOT, 'data', 'chars', 'roster.json')
RENAMES = os.path.join(ROOT, 'data', 'chars', 'renames.json')
OUT_JSON = os.path.join(ROOT, 'data', 'chars', 'gallery.json')
GAL = os.path.join(ROOT, 'chars', 'gallery')
MAX_SAMPLES = 3
MAX_W = 420


def load_jsonl(p):
    return [json.loads(l) for l in open(p, encoding='utf-8')] if os.path.exists(p) else []


def chapter_clusters(rows, thr=0.45):
    """同 s5_cluster 的聚类，但保留 char → panel 的位置信息。"""
    items = []          # (page, panel_id, name, appearance)
    for r in rows:
        for pn in r['panels']:
            for c in pn.get('chars') or []:
                items.append((r['page'], pn.get('id'), (c.get('name') or '').strip(),
                              (c.get('appearance') or '').strip()))
    cls = []
    for page, panel, name, ap in items:
        key = C.attrs(ap) or C.attrs(name)
        best, bs = None, 0.0
        for c in cls:
            s = C.sim(key, c['attrs'])
            if s > bs:
                best, bs = c, s
        if best is not None and bs >= thr:
            best['items'].append((page, panel, name, ap))
            best['attrs'] |= key
            if name and not name.startswith('unknown'):
                best.setdefault('names', []).append(name)
        else:
            cls.append({'attrs': set(key), 'items': [(page, panel, name, ap)],
                        'names': [name] if name and not name.startswith('unknown') else [],
                        'rep': ap or name})
    cls.sort(key=lambda c: (-len({i[0] for i in c['items']}), -len(c['items'])))
    return cls


def panel_px(r, panel_id):
    for pn in r['panels']:
        if pn.get('id') == panel_id and pn.get('bbox'):
            return pn['bbox']
    return None


def crop_panel(img_path, bbox, out_path, pad=0.02):
    im = Image.open(img_path).convert('RGB')
    W, H = im.size
    x, y, w, h = bbox
    x0 = max(0, int((x / 1000 - pad) * W))
    y0 = max(0, int((y / 1000 - pad) * H))
    x1 = min(W, int((x / 1000 + w / 1000 + pad) * W))
    y1 = min(H, int((y / 1000 + h / 1000 + pad) * H))
    if x1 - x0 < 30 or y1 - y0 < 30:
        return False
    c = im.crop((x0, y0, x1, y1))
    if c.size[0] > MAX_W:
        c = c.resize((MAX_W, int(c.size[1] * MAX_W / c.size[0])), Image.LANCZOS)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    c.save(out_path, quality=90)
    return True


def main():
    rows = load_jsonl(PANELS)
    idx = json.load(open(os.path.join(ROOT, 'data', 'index.json'), encoding='utf-8'))
    ci_of = {(e['vol'], e['chapter']): e['chapter_index'] for e in idx['entries']}
    by_ch = defaultdict(list)
    for r in rows:
        by_ch[(r['vol'], r['chapter'])].append(r)

    renames = {}
    if os.path.exists(RENAMES):
        renames = json.load(open(RENAMES, encoding='utf-8'))

    os.makedirs(GAL, exist_ok=True)
    persons = []
    for (vol, chapter), rs in sorted(by_ch.items()):
        ci = ci_of.get((vol, chapter), 0)
        cls = chapter_clusters(rs)
        for k, c in enumerate(cls, 1):
            pid = 'v%dc%02d-%02d' % (vol, ci, k)
            pages = sorted({i[0] for i in c['items']})
            if len(pages) < 1:
                continue
            # 选样本：按格面积从大到小，每页最多一张
            cand = []
            rs_by_page = {r['page']: r for r in rs}
            seen_pages = set()
            for page, panel, name, ap in sorted(c['items'], key=lambda t: t[0]):
                if page in seen_pages:
                    continue
                bb = panel_px(rs_by_page[page], panel)
                if not bb:
                    continue
                cand.append((page, panel, bb))
                seen_pages.add(page)
            samples = []
            for page, panel, bb in cand[:MAX_SAMPLES]:
                fn = 'p%04d_%s.jpg' % (page, panel)
                out = os.path.join(GAL, pid, fn)
                if crop_panel(os.path.join(ROOT, rs_by_page[page]['file']), bb, out):
                    samples.append({'page': page, 'panel': panel,
                                    'file': os.path.relpath(out, ROOT).replace('\\', '/')})
            name = renames.get(pid) or (c['names'][0] if c['names'] else None)
            persons.append({
                'pid': pid, 'name': name,
                'status': 'named' if name else ('model_guess' if c['names'] else 'unknown'),
                'vol': vol, 'chapter': chapter,
                'pages': pages, 'n': len(c['items']),
                'appearance': c['rep'][:120],
                'attrs': sorted(c['attrs']),
                'samples': samples,
            })

    json.dump({'updated': 'auto', 'count': len(persons), 'persons': persons},
              open(OUT_JSON, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # —— 把已命名条目的参考图回挂到人物卡 ——
    roster = json.load(open(ROSTER, encoding='utf-8'))
    by_name = {c['name']: c for c in roster['chars']}
    attached = 0
    for p in persons:
        if not p['name'] or p['name'] not in by_name:
            continue
        card = by_name[p['name']]
        refs = card.setdefault('refs', [])
        for s in p['samples']:
            if s['file'] not in refs:
                refs.append(s['file'])
                attached += 1
        card['refs'] = refs[-24:]
    json.dump(roster, open(ROSTER, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    named = sum(1 for p in persons if p['status'] == 'named')
    guess = sum(1 for p in persons if p['status'] == 'model_guess')
    unk = len(persons) - named - guess
    print('图鉴条目 %d ｜ 已命名 %d ｜ 模型猜测 %d ｜ 未命名 %d'
          % (len(persons), named, guess, unk))
    print('参考图张数', sum(len(p['samples']) for p in persons))
    with_refs = sum(1 for c in roster['chars'] if c.get('refs'))
    print('人物卡挂图：%d 人 / 新增 %d 张' % (with_refs, attached))
    print('->', OUT_JSON)


if __name__ == '__main__':
    sys.exit(main())
