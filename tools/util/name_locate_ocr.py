# -*- coding: utf-8 -*-
"""更准的定位：用 OCR 文本框坐标 ∩ 画格 bbox（空间匹配），而不是只看 VLM 对话字段。

- OCR 有 8332 行文本（带 box），而 panels.jsonl 只有 2112 格带对白 → 之前漏掉很多
- 匹配规则：文本行中心落在哪个画格 bbox 内 → 该画格 → 该画格的头图
"""
import io
import json
import os
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
H4 = 'chars/temp/heads_v4/'

panels = {pg['page']: pg for pg in
          (json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8'))}
ocr = [json.loads(l) for l in io.open('data/ocr.jsonl', encoding='utf-8')]

by_panel = defaultdict(list)
by_page = defaultdict(list)
for h in os.listdir(H4):
    p, pa, k = h[:-4].split('_')[:3]
    by_panel[(int(p), pa)].append(h)
    by_page[int(p)].append(h)


def containing_panel(pg_page, box):
    """文本框中心落在哪个画格里（取包含它的最小画格）。"""
    pg = panels.get(pg_page)
    if not pg:
        return None
    cx = (box[0] + box[2]) / 2
    cy = (box[1] + box[3]) / 2
    best = None
    for pa in pg['panels']:
        x1, y1, x2, y2 = pa['bbox'][:4]
        if x1 <= cx <= x2 and y1 <= cy <= y2:
            area = (x2 - x1) * (y2 - y1)
            if best is None or area < best[0]:
                best = (area, pa)
    return best[1] if best else None


NAMES = ['狗哥', '明王', '索灵', '郑先生', '周汝琦', '李大夫', '炎帝', '老王', '孙亚',
         '潘铁右', '刘瓷', '无限', '玄离', '老君', '清凝', '皇受', '阿根', '罗小黑']
res = {}
for nm in NAMES:
    pages, panel_hits = set(), []
    for r in ocr:
        for ln in (r.get('lines') or []):
            if nm in (ln.get('text') or ''):
                pages.add(r['page'])
                pa = containing_panel(r['page'], ln['box'])
                if pa:
                    panel_hits.append((r['page'], pa['id'], ln['text'][:24],
                                       (pa.get('dialogue') or '')[:24]))
    ph = sum(len(by_panel.get((p, pid), [])) for p, pid, _, _ in panel_hits)
    res[nm] = {'pages': sorted(pages), 'n_pages': len(pages),
               'panels': [[p, pid] for p, pid, _, _ in panel_hits],
               'n_panel_heads': ph,
               'n_page_heads': sum(len(by_page.get(p, [])) for p in pages),
               'samples': [[p, pid, t, d] for p, pid, t, d in panel_hits[:6]]}
    if pages:
        print('%-6s 出现 %3d 页 ｜ 命中画格 %3d ｜ 命中格内头图 %3d ｜ 该页头图 %4d'
              % (nm, len(pages), len(panel_hits), ph,
                 sum(len(by_page.get(p, [])) for p in pages)))
    else:
        print('%-6s 未出现' % nm)

json.dump(res, io.open('data/tmp/name_locations_ocr.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n=== 与之前（只看 VLM 对话字段）对比 ===')
old = json.load(io.open('data/tmp/name_locations.json', encoding='utf-8'))
print('  %-8s %-14s %-14s' % ('名字', '旧:命中格', '新:命中格'))
for nm in NAMES:
    o = old.get(nm, {}).get('panels', [])
    n = res[nm]['panels']
    if not o and not n:
        continue
    print('  %-8s %-14d %-14d %s' % (nm, len(o), len(n),
                                    '↑ 新增' if len(n) > len(o) else ''))
print('\n-> data/tmp/name_locations_ocr.json')
