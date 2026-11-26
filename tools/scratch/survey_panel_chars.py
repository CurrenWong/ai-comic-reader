# -*- coding: utf-8 -*-
"""把「格级 chars」的真实家底量清楚：schema、覆盖、名字分布、可链接性、外推全量成本。
"""
import io
import json
import os
import re
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {}
for p, v in T['person'].items():
    for e in v['entries']:
        ident[e['file']] = p

panel_keys, char_keys = Counter(), Counter()
n_page = n_panel = n_panel_with_chars = 0
n_chars = 0
names = Counter()
conf = []
char_has_bbox = 0
shots = Counter()
panels_with_bubble_but_no_char = 0
pages_with_chars = 0

# OCR 行落格（用于算"有台词但格内无人物描述"）
ocr_pages = {}
for line in io.open('data/ocr.jsonl', encoding='utf-8'):
    r = json.loads(line)
    ocr_pages[r['file']] = r


def nb(b):
    a, c, d, e = [float(x) for x in b]
    if c > a and d > c and e > d:
        return (a, c, d, e)
    return (a, c, a + d, c + e)


n_text_panel = 0
for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    rec = json.loads(line)
    v = rec.get('vlm') or {}
    f = rec.get('file')
    n_page += 1
    panels = v.get('panels') or []
    n_panel += len(panels)
    pc = 0
    for pn in panels:
        panel_keys.update(pn.keys())
        if pn.get('shot'):
            shots[pn['shot']] += 1
        cs = pn.get('chars') or []
        if cs:
            n_panel_with_chars += 1
            pc += len(cs)
            for c in cs:
                char_keys.update(c.keys())
                n_chars += 1
                names[c.get('name') or '?'] += 1
                if c.get('conf') is not None:
                    conf.append(float(c['conf']))
                if any(k in c for k in ('bbox', 'box', 'pos', 'region')):
                    char_has_bbox += 1
        # 有台词的格
        b = nb(pn['bbox']) if pn.get('bbox') else None
        if b:
            lines = (ocr_pages.get(f) or {}).get('lines', [])
            hit = 0
            for ln in lines:
                bb = ln.get('norm') or ln.get('box')
                if not bb:
                    continue
                x0, y0, x1, y1 = nb(bb)
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                if b[0] <= cx <= b[2] and b[1] <= cy <= b[3]:
                    hit += 1
            if hit:
                n_text_panel += 1
                if not cs:
                    panels_with_bubble_but_no_char += 1
    if pc:
        pages_with_chars += 1

print('=== 页级/格级结构 ===')
print('  页：%d ｜ 格：%d ｜ 有 chars 的格：%d (%.0f%%) ｜ 有 chars 的页：%d'
      % (n_page, n_panel, n_panel_with_chars, 100 * n_panel_with_chars / n_panel,
         pages_with_chars))
print('  panel 字段：%s' % dict(panel_keys))
print('  char 字段 ：%s' % dict(char_keys))
print('  人物条目总数：%d ｜ 平均每格 %.1f 人' % (n_chars, n_chars / max(1, n_panel_with_chars)))
print('  chars 带位置(bbox/pos)的条目：%d (%.0f%%)'
      % (char_has_bbox, 100 * char_has_bbox / max(1, n_chars)))
print('  景别分布：%s' % dict(shots.most_common(8)))
print('  平均置信度：%.2f' % (sum(conf) / max(1, len(conf))))
print('  有台词的格：%d ｜ 其中格内无人物描述：%d (%.0f%%)'
      % (n_text_panel, panels_with_bubble_but_no_char,
         100 * panels_with_bubble_but_no_char / max(1, n_text_panel)))

print('\n=== 名字分布（VLM 起的名）===')
unk = sum(c for n, c in names.items() if n.startswith('unknown'))
real = {n: c for n, c in names.items() if not n.startswith('unknown')}
print('  unknown_* 占比：%d / %d (%.0f%%)' % (unk, n_chars, 100 * unk / n_chars))
print('  VLM 直接叫出名字的：%d 种' % len(real))
for n, c in sorted(real.items(), key=lambda x: -x[1])[:20]:
    print('    %-12s %4d' % (n, c))
print('  真值表里的 5 人：%s' % '  '.join(
    '%s=%d' % (p, sum(c for n, c in names.items() if n == p)) for p in T['person']))

# 外推
print('\n=== 全量外推（基于 30 页实测 ×34.3）===')
print('  格总数 ≈ %d ｜ 有 chars 的格 ≈ %d ｜ 人物条目 ≈ %d'
      % (int(n_panel / 30 * 1028), int(n_panel_with_chars / 30 * 1028),
         int(n_chars / 30 * 1028)))
print('  → 若只对「有台词的格」补说话人：%d 格 ≈ %d 次调用（每次带 1-3 格图 + 该格 OCR）'
      % (int(n_text_panel / 30 * 1028), int(n_text_panel / 30 * 1028)))

# 身份可链接性：appearance 文本 vs 真值表描述
import difflib
descs = [e.get('desc') or '' for v in T['person'].values() for e in v['entries'] if e.get('desc')]
print('\n=== 身份可链接性（VLM 的 appearance 文本 vs 真值表外貌描述）===')
print('  真值表带描述的条目：%d ｜ 唯一描述串：%d'
      % (len(descs), len(set(descs))))
sample = []
for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    rec = json.loads(line)
    for pn in (rec.get('vlm') or {}).get('panels') or []:
        for c in pn.get('chars') or []:
            a = c.get('appearance') or ''
            if a and len(sample) < 6:
                sample.append((c.get('name'), a))
    if len(sample) >= 6:
        break
for n, a in sample:
    best = max(descs, key=lambda d: difflib.SequenceMatcher(None, a, d).ratio()) if descs else ''
    r = difflib.SequenceMatcher(None, a, best).ratio() if best else 0
    print('  %-12s %s' % (n, a[:46]))
    print('      最像真值表描述：%s  (相似度 %.2f)' % (best[:40], r))
