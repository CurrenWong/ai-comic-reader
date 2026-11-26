# -*- coding: utf-8 -*-
"""P0 试点（零成本部分）：L1 格层 + L2 气泡层 + 本地说话人候选池。
只用本地数据：pages.vlm.jsonl(格 bbox) + ocr.jsonl(带坐标的行) + heads_v4(头图, 文件名含页/格号) + truth_final(身份)
产出：data/tmp/pilot_l1_l2.json + 抽检接触印像
"""
import io
import json
import os
import re
from collections import defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
PILOT = ['ch002-〇一清凝', 'ch005-〇四玄离', 'ch027-二六无限']

# ---------- 载入 ----------
vlm_pages = {}
for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(line)
    vlm_pages[r['file']] = r.get('vlm') or {}
print('pages.vlm.jsonl: %d 页' % len(vlm_pages))
sample = next(iter(vlm_pages.items()))
print('panels 字段样例：', json.dumps(sample[1].get('panels', [])[:2], ensure_ascii=False)[:400])

ocr_pages = {}
for line in io.open('data/ocr.jsonl', encoding='utf-8'):
    r = json.loads(line)
    ocr_pages[r['page']] = r
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {}
for p, v in T['person'].items():
    for e in v['entries']:
        ident[e['file']] = p

# 头图 → (页, 格)  ← 文件名 p<page>_<panel>_<head>
heads = defaultdict(list)
for f in sorted(os.listdir('chars/temp/heads_v4')):
    if not f.lower().endswith(('.jpg', '.jpeg', '.png')):
        continue
    m = re.match(r'(\d+)_(\d+)_(\d+)\.', f)
    if not m:
        continue
    pg, panel = int(m.group(1)), int(m.group(2))
    path = 'chars/temp/heads_v4/' + f
    heads[(pg, panel)].append({'file': path, 'name': ident.get(path),
                                'bbox': None})


def norm_bbox(b):
    """归一化 bbox → (x0,y0,x1,y1) 0-1000；兼容 [x,y,w,h] 与 [x1,y1,x2,y2]。"""
    if not b or len(b) != 4:
        return None
    a, c, d, e = [float(x) for x in b]
    if c > a and d > c and e > d:          # 看着像 x1,y1,x2,y2
        return (a, c, d, e)
    return (a, c, a + d, c + e)


def in_box(cx, cy, box):
    return box[0] <= cx <= box[2] and box[1] <= cy <= box[3]


stat = defaultdict(int)
out_chapters = {}
for ch in PILOT:
    files = [f for f in vlm_pages if ('/' + ch + '/') in f]
    chap = {'panels': [], 'stats': {}}
    for f in sorted(files):
        pg = None
        for p, r in ocr_pages.items():
            if r.get('file') == f:
                pg = p
                break
        if pg is None:
            continue
        panels = vlm_pages[f].get('panels') or []
        pboxes = []
        for pn in panels:
            b = None
            for key in ('bbox', 'box', 'rect', 'region'):
                if isinstance(pn, dict) and key in pn:
                    b = norm_bbox(pn.get(key))
                    break
            if b:
                pboxes.append(b)
        stat['页'] += 1
        stat['格'] += len(pboxes)
        lines = ocr_pages[pg].get('lines', [])
        stat['OCR行'] += len(lines)
        # L1：把每个 OCR 行落到格
        assign = defaultdict(list)
        for ln in lines:
            nb = ln.get('norm') or ln.get('box')
            b = norm_bbox(nb)
            if not b:
                continue
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            hit = None
            for i, pb in enumerate(pboxes):
                if in_box(cx, cy, pb):
                    hit = i
                    break
            assign[hit if hit is not None else -1].append((b, ln.get('text', '')))
        stat['行落到格内'] += sum(len(v) for k, v in assign.items() if k >= 0)
        # L2：格内按行聚成气泡（相邻行、间距小 → 同一气泡）
        for pi, pb in enumerate(pboxes):
            got = assign.get(pi, [])
            bubbles, cur, last = [], [], None
            for b, txt in sorted(got, key=lambda x: (x[0][1], x[0][0])):
                if last and abs(b[1] - last[3]) <= max(18, (last[3] - last[1]) * 0.8):
                    cur.append((b, txt))
                else:
                    if cur:
                        bubbles.append(cur)
                    cur = [(b, txt)]
                last = b
            if cur:
                bubbles.append(cur)
            hs = heads.get((pg, pi + 1), []) or heads.get((pg, pi), [])
            named = [h for h in hs if h['name']]
            chap['panels'].append({
                'page': pg, 'file': f, 'panel': pi + 1, 'bbox': pb,
                'bubbles': [{'text': '／'.join(t for _, t in b),
                             'bbox': [min(x[0][0] for x in b), min(x[0][1] for x in b),
                                      max(x[0][2] for x in b), max(x[0][3] for x in b)]}
                            for b in bubbles],
                'heads_in_panel': len(hs),
                'heads_known': [h['name'] for h in named],
                'head_files': [h['file'] for h in hs],
                'unassigned_lines': len(assign.get(-1, [])),
            })
            if bubbles:
                stat['有气泡的格'] += 1
                stat['气泡总数'] += len(bubbles)
            if hs:
                stat['有头的格'] += 1
                stat['头图总数'] += len(hs)
                if named:
                    stat['头图已命名'] += len(named)
    out_chapters[ch] = chap
    print('\n【%s】页 %d  格 %d' % (ch, len(chap['panels']), len(chap['panels'])))

print('\n=== P0 统计（L1+L2，本地零成本）===')
for k, v in stat.items():
    print('  %-12s %d' % (k, v))
json.dump(out_chapters, io.open('data/tmp/pilot_l1_l2.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n写出 data/tmp/pilot_l1_l2.json')

# 说话人候选池可行性
n_pan = sum(len(c['panels']) for c in out_chapters.values())
n_bub = sum(len(p['bubbles']) for c in out_chapters.values() for p in c['panels'])
n_bub_with_head = sum(1 for c in out_chapters.values() for p in c['panels']
                       if p['bubbles'] and p['heads_in_panel'])
print('\n=== VLM 阶段成本估算（基于实测格/气泡数）===')
print('  有气泡的格：%d ；其中同格有头图：%d (%.0f%%)'
      % (n_bub_with_head, n_bub_with_head, 100 * n_bub_with_head / max(1, n_bub)))
scale = 1028 / max(1, sum(1 for _ in vlm_pages))
print('  试点 %d 页 → 全书 %d 页，放大 ×%.0f' % (sum(1 for _ in vlm_pages), 1028, 1028 / max(1, sum(1 for _ in vlm_pages))))
print('  预计全量：有气泡的格约 %d 个，气泡约 %d 个'
      % (int(n_bub_with_head * 1028 / max(1, len([p for c in out_chapters.values() for p in c['panels']]))),
         int(n_bub * 1028 / max(1, len([p for c in out_chapters.values() for p in c['panels']])))))
