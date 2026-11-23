# -*- coding: utf-8 -*-
"""检查文本层覆盖率与质量，并做一次「我到底能读到什么」的实样演示。"""
import io
import json
import os
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')

# OCR
ocr = [json.loads(l) for l in io.open('data/ocr.jsonl', encoding='utf-8') if l.strip()]
print('OCR：%d 页；有文本行的 %d 页；总行数 %d'
      % (len(ocr), sum(1 for r in ocr if r.get('n')), sum(r.get('n', 0) for r in ocr)))
lens = [r.get('n', 0) for r in ocr]
print('  每页行数：中位 %d，最多 %d，为 0 的 %d 页'
      % (sorted(lens)[len(lens) // 2], max(lens), sum(1 for x in lens if x == 0)))
print('  示例（页 %s）：' % ocr[5].get('page'))
for t in (ocr[5].get('lines') or [])[:6]:
    print('     %s' % (t if isinstance(t, str) else t)[:90])

# pages.vlm
vlm = [json.loads(l) for l in io.open('data/pages.vlm.jsonl', encoding='utf-8') if l.strip()]
print('\nVLM 页描述：%d 页' % len(vlm))
print('  示例：%s' % str(vlm[5].get('vlm'))[:300])

# panels
pan = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8') if l.strip()]
has_sum = sum(1 for p in pan if p.get('page_summary'))
print('\n分镜：%d 页；有 page_summary 的 %d 页' % (len(pan), has_sum))
print('  示例摘要：%s' % str(pan[5].get('page_summary'))[:300])

# index
idx = json.load(io.open('data/index.json', encoding='utf-8'))
print('\n书目：book=%s，chapters=%d，pages=%d，entries=%d'
      % (idx.get('book'), len(idx.get('chapters') or []), len(idx.get('pages') or []),
         len(idx.get('entries') or [])))
ch = (idx.get('chapters') or [])[:5]
print('  前 5 章：%s' % str(ch)[:300])

# ---------- 实样：挑几页，把「我读到的全部」拼出来 ----------
final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
by_page = defaultdict(list)
for p in ['清凝', '老君', '无限', '玄离']:
    for e in final['person'][p]['entries']:
        if e['page']:
            by_page[e['page']].append(p)
ocr_by = {r.get('page'): r for r in ocr}
vlm_by = {}
for r in vlm:
    f = str(r.get('file') or '')
    if 'p' in f:
        try:
            vlm_by[int(f.split('p')[-1].split('.')[0])] = r.get('vlm')
        except Exception:
            pass
pan_by = {p.get('page'): p for p in pan}
chof = {p.get('page'): p.get('chapter') for p in pan}

print('\n=== 实样：真值表里同时有两个人以上的页，我读到的全部内容 ===')
multi = sorted([pg for pg, ps in by_page.items() if len(set(ps)) >= 2])
print('这类页共 %d 页：%s' % (len(multi), multi[:20]))
for pg in multi[:2]:
    print('\n------ 第 %d 页（第 %s 章）------' % (pg, chof.get(pg)))
    print('[已登记人物] %s' % Counter(by_page[pg]))
    ps = pan_by.get(pg, {}).get('page_summary')
    print('[分镜摘要] %s' % (str(ps)[:400] if ps else '（无）'))
    v = vlm_by.get(pg)
    print('[整页描述] %s' % (str(v)[:400] if v else '（无）'))
    ls = ocr_by.get(pg, {}).get('lines') or []
    print('[OCR 对白/文字] %d 行' % len(ls))
    for t in ls[:10]:
        print('    %s' % (t if isinstance(t, str) else t)[:100])
