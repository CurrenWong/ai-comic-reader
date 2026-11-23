# -*- coding: utf-8 -*-
"""演示：仅凭文本层 + 角色表，我能把一页/一章还原到什么程度。"""
import io
import json
import os
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')

ocr = [json.loads(l) for l in io.open('data/ocr.jsonl', encoding='utf-8') if l.strip()]
vlm = [json.loads(l) for l in io.open('data/pages.vlm.jsonl', encoding='utf-8') if l.strip()]
pan = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8') if l.strip()]
heads = [json.loads(l) for l in io.open('data/heads.jsonl', encoding='utf-8') if l.strip()]

print('=== 覆盖 ===')
print('OCR      %4d 页（有文字 %d 页）'
      % (len(ocr), sum(1 for r in ocr if r.get('n'))))
ok_vlm = [r for r in vlm if isinstance(r.get('vlm'), dict) and r['vlm'].get('panels')]
print('页面VLM  %4d 页（含分镜 %d 页，分镜总数 %d）'
      % (len(vlm), len(ok_vlm), sum(len(r['vlm']['panels']) for r in ok_vlm)))
print('分镜表   %4d 页（有页摘要 %d 页）'
      % (len(pan), sum(1 for p in pan if p.get('page_summary'))))
print('头图检出 %4d 页 / %d 个头'
      % (len(heads), sum(len(h.get('heads') or []) for h in heads)))

# 页码 → 各种文本
pan_by = {p.get('page'): p for p in pan}
ocr_by = {r.get('page'): r for r in ocr}


def vlm_of(page):
    for r in ok_vlm:
        f = str(r.get('file') or '')
        if f.endswith('p%04d.jpg' % page) or f.endswith('/p%04d.jpg' % page):
            return r['vlm']
    return None


final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
by_page = defaultdict(list)
for p in ['清凝', '老君', '无限', '玄离']:
    for e in final['person'][p]['entries']:
        if e['page']:
            by_page[e['page']].append((p, os.path.basename(e['file'])))

multi = sorted(pg for pg, v in by_page.items() if len({p for p, _ in v}) >= 2)

print('\n=== 实样 1：同时有多个已登记人物的页 ===')
for pg in multi[:2]:
    print('\n---- 第 %d 页（第 %s 章）----'
          % (pg, pan_by.get(pg, {}).get('chapter')))
    print('[角色表命中] %s' % Counter(p for p, _ in by_page[pg]))
    ps = pan_by.get(pg, {}).get('page_summary')
    if ps:
        print('[页摘要] %s' % str(ps)[:500])
    v = vlm_of(pg)
    if v:
        for pl in v['panels'][:3]:
            print('[分镜 %s] 景别=%s' % (pl.get('id'), pl.get('shot')))
            for c in (pl.get('chars') or [])[:3]:
                print('    人物：%s ｜ %s ｜ %s ｜ %s'
                      % (c.get('name'), str(c.get('appearance'))[:40],
                         str(c.get('pose'))[:30], str(c.get('emotion'))[:20]))
            if pl.get('action'):
                print('    动作：%s' % str(pl['action'])[:140])
    ls = ocr_by.get(pg, {}).get('lines') or []
    if ls:
        print('[对白 %d 行] %s' % (len(ls), ' / '.join(
            str(x.get('text')) for x in ls[:8])))

print('\n=== 实样 2：挑一章，看我能否还原剧情 ===')
chs = Counter(str(p.get('chapter')) for p in pan)
print('章节页数分布（前 8）：%s' % chs.most_common(8))
target = None
for c, n in chs.most_common(30):
    if c not in ('front', 'None') and n >= 15:
        pgs = sorted(p.get('page') for p in pan if str(p.get('chapter')) == c)
        if any(len({pp for pp, _ in by_page.get(g, [])}) >= 1 for g in pgs):
            target = (c, pgs)
            break
if target:
    c, pgs = target
    print('\n选第 %s 章（%d 页：%d–%d）' % (c, len(pgs), pgs[0], pgs[-1]))
    who = Counter()
    for g in pgs:
        for p, _ in by_page.get(g, []):
            who[p] += 1
    print('本章角色表命中的头图：%s' % dict(who))
    for g in pgs[:10]:
        ps = pan_by.get(g, {}).get('page_summary')
        ls = ocr_by.get(g, {}).get('lines') or []
        txt = ' / '.join(str(x.get('text')) for x in ls[:4])
        print('  p%-5d %s' % (g, (str(ps) if ps else '（无摘要）')[:120]))
        if txt:
            print('         对白：%s' % txt[:110])
        if by_page.get(g):
            print('         我方角色表命中：%s' % Counter(p for p, _ in by_page[g]))
