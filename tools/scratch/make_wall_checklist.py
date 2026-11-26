# -*- coding: utf-8 -*-
"""生成头图墙核对清单（人读 md + 机读 json + 灌回脚本），让"看墙报错"变成可执行回路。"""
import io
import json
import os
from collections import defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/pilot5'
META = json.load(io.open(os.path.join(OUT, 'rerun_heads_meta.json'), encoding='utf-8'))
FIN = json.load(io.open(os.path.join(OUT, 'final.json'), encoding='utf-8'))

# 说话人（若该头被指为某句台词的说话人）
says = defaultdict(list)
for r in FIN:
    for ln in r['lines']:
        key = (r['tag'], ln.get('panel'))
        says[key].append(ln)
GROUPS = ['清凝', '老君', '玄离', '无限', '明王', '未定']

# 头号 h 从文件名推（与 v10 头图墙同一套，保证编号一致）
import glob
import re
FILES = defaultdict(list)
for p in glob.glob(os.path.join(OUT, 'rerun_*_g*_h*.jpg')):
    mm = re.match(r'rerun_(.+)_g(\d+)_h(\d+)\.jpg$', os.path.basename(p))
    if mm:
        FILES[(mm.group(1), int(mm.group(2)))].append((int(mm.group(3)), p))
for k in FILES:
    FILES[k].sort()
used = set()
PAIRS = []
for m in META:
    k = (m['tag'], m['panel'])
    cand = [p for _, p in FILES.get(k, []) if p not in used]
    if not cand:
        PAIRS.append({**m, 'file': '', 'h': 0})
        continue
    used.add(cand[0])
    PAIRS.append({**m, 'file': cand[0],
                  'h': int(re.search(r'_h(\d+)\.jpg$', cand[0]).group(1))})

byg = defaultdict(list)
for i, m in enumerate(PAIRS, 1):
    byg[m['name'] or '未定'].append((i, m))
for g in byg:
    byg[g].sort(key=lambda x: -(x[1].get('sim') or 0))

items = []
md = ['# P0-5 头图墙核对清单（107 张）', '',
      '> 配套图：`data/tmp/pilot5/头图墙_107张.jpg`（单独发的）与 '
      '`P0五页_框版+头图墙+独立头图.zip`',
      '> **回话格式**：`清凝 3-5 = 索灵`（组 行-列）或 `老君 1-2 = 不属于五人`；',
      '> 也可用编号：`H014 = 索灵`。不确定的跳过。', '',
      '## 逐组清单', '']
for g in GROUPS:
    lst = byg.get(g, [])
    if not lst:
        continue
    md.append('### %s 组（%d 张）' % (g, len(lst)))
    md.append('')
    md.append('| 组内位置 | 编号 | 相似度 | 页-格-头 | 证据 | 外貌描述 | 可能说的台词 |')
    md.append('|---|---|---|---|---|---|---|')
    for n, (i, m) in enumerate(lst, 1):
        row, col = (n - 1) // 10 + 1, (n - 1) % 10 + 1
        page = m['tag'].split('_p')[-1]
        key = (m['tag'], m['panel'])
        sp = '｜'.join('「%s」' % (x['text'] or '')[:12] for x in says.get(key, [])[:1])
        md.append('| %d-%d | H%03d | %.2f | p%s-%d-%d | %s | %s | %s |'
                  % (row, col, i, m['sim'] or 0.0, page, m['panel'], m['h'],
                     m['why'], (m['desc'] or '')[:24], sp or '—'))
        items.append({'id': 'H%03d' % i, 'group': g, 'pos': '%d-%d' % (row, col),
                      'sim': m['sim'], 'tag': m['tag'], 'page': page,
                      'panel': m['panel'], 'h': m['h'],
                      'desc': m['desc'], 'why': m['why'],
                      'crop': m.get('file', '')})
    md.append('')
md += ['## 回话示例', '', '```',
       '清凝 2-4 = 索灵        # 组 行-列 定位',
       'H014 = 索灵            # 或用编号',
       'H027 = 不属于五人        # 确认是别人但你也不知道名字',
       'H033 = 框错             # 这张根本不是头/切错了',
       '```', '']
io.open('docs/P0五页头图墙核对清单.md', 'w', encoding='utf-8').write('\n'.join(md))
json.dump(items, io.open(os.path.join(OUT, 'wall_items.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('写出 docs/P0五页头图墙核对清单.md（%d 条）' % len(items))

script = '''# -*- coding: utf-8 -*-
"""把头图墙的核对结果灌回（更新 rerun_heads_meta.json + 归档到新名字目录 + 出新角色候选）。
用法：python tools/scratch/apply_wall_verdicts.py 判定.json
判定.json：{"H014": "索灵", "清凝 2-4": "索灵", "H027": "不属于五人", "H033": "框错"}
"""
import io
import json
import os
import shutil
import sys
from collections import defaultdict

os.chdir(r'D:\\Project\\AI_comic_reader')
OUT = 'data/tmp/pilot5'
META = json.load(io.open(os.path.join(OUT, 'rerun_heads_meta.json'), encoding='utf-8'))
ITEMS = json.load(io.open(os.path.join(OUT, 'wall_items.json'), encoding='utf-8'))
by_id = {x['id']: x for x in ITEMS}
by_pos = {('%s %s' % (x['group'], x['pos'])): x for x in ITEMS}

path = sys.argv[1] if len(sys.argv) > 1 else 'data/tmp/pilot5/verdicts.json'
verdict = json.load(io.open(path, encoding='utf-8'))
changed, newchars = [], defaultdict(list)
for k, v in verdict.items():
    it = by_id.get(k.strip()) or by_pos.get(' '.join(k.split()))
    if not it:
        print('跳过（找不到）：%s' % k)
        continue
    old = it['group']
    for m in META:
        if m['tag'] == it['tag'] and m['panel'] == it['panel'] and m['h'] == it['h']:
            m['name'] = None if v in ('不属于五人', '框错') else v
            m['user_verified'] = True
            m['old_name'] = old
    changed.append((it['id'], old, v))
    if v not in ('不属于五人', '框错', '未定'):
        newchars[v].append(it['id'])
    # 归档单张到头图目录
    src = it.get('crop')
    if src and os.path.exists(src):
        d = os.path.join(OUT, '头图单张', v)
        os.makedirs(d, exist_ok=True)
        shutil.copy2(src, os.path.join(d, os.path.basename(src)))
json.dump(META, io.open(os.path.join(OUT, 'rerun_heads_meta.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('已灌入 %d 条：' % len(changed))
for i, o, n in changed:
    print('  %s  %s → %s' % (i, o, n))
print('\\n按新名字汇总（新角色候选）：')
for n, ids in sorted(newchars.items(), key=lambda x: -len(x[1])):
    print('  %-10s %d 张：%s' % (n, len(ids), '，'.join(ids)))
'''
io.open('tools/scratch/apply_wall_verdicts.py', 'w', encoding='utf-8').write(script)
print('写出 tools/scratch/apply_wall_verdicts.py')
