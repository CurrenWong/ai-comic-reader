# -*- coding: utf-8 -*-
"""名字 → 页码 → 格 → 头图：为每个新角色名生成"种子线索卡"。

思路：台词里出现某个名字的那一页/那一格，很可能画着该角色。
再叠加已有的头图坐标（heads_v4 文件名 = 页_格_序号），定位到具体头图。
"""
import io
import json
import os
import re
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

panels = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8')]
heads = sorted(os.listdir('chars/temp/heads_v4'))
# 头图：页 → 格 → 文件
by_page = defaultdict(list)
by_panel = defaultdict(list)
for h in heads:
    p, pa, k = h[:-4].split('_')[:3]
    by_page[int(p)].append(h)
    by_panel[(int(p), pa)].append(h)
print('头图 %d 张，覆盖 %d 页' % (len(heads), len(by_page)))

# panel 里的 dialogue / chars 字段覆盖度
nd = sum(1 for pg in panels for pa in pg['panels'] if (pa.get('dialogue') or '').strip())
nc = sum(1 for pg in panels for pa in pg['panels']
         if pa.get('chars'))
print('panel 总数 %d，有对白 %d，chars 非空 %d'
      % (sum(len(pg['panels']) for pg in panels), nd, nc))
ex = [pa for pg in panels for pa in pg['panels'] if pa.get('chars')][:3]
for pa in ex:
    print('  chars 示例:', pa.get('chars'), '| dialogue:', (pa.get('dialogue') or '')[:40])

NAMES = ['狗哥', '明王', '索灵', '郑先生', '周汝琦', '李大夫', '炎帝', '老王', '孙亚',
         '潘铁右', '刘瓷', '无限', '玄离', '老君', '清凝']
res = {}
for nm in NAMES:
    pgs = set()
    pans = []
    for pg in panels:
        txt = pg.get('page_summary') or ''
        if nm in txt:
            pgs.add(pg['page'])
        for pa in pg['panels']:
            text = ((pa.get('dialogue') or '') + ' ' + (pa.get('text_in_panel') or '')
                    + ' ' + (pa.get('action') or ''))
            if nm in text:
                pgs.add(pg['page'])
                pans.append((pg['page'], pa['id']))
    nh = sum(len(by_page.get(p, [])) for p in pgs)
    npan = sum(len(by_panel.get(k, [])) for k in pans)
    res[nm] = {'pages': sorted(pgs), 'n_pages': len(pgs), 'n_heads': nh,
               'panels': pans[:400], 'n_panel_heads': npan}
    print('%-6s 提到 %3d 页 | 命中格 %3d 个 | 那些页上头图 %4d 张 | 命中格里头图 %3d 张'
          % (nm, len(pgs), len(pans), nh, npan))
json.dump({k: {kk: vv for kk, vv in v.items()} for k, v in res.items()},
          io.open('data/tmp/name_locations.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/name_locations.json')
