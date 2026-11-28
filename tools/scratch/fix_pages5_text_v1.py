# -*- coding: utf-8 -*-
"""台词精校：让 VLM 逐行抄录页面文字，以 OCR 行号为锚，修正乱码。

每页 1 次调用（共 5 次）。输出 data/tmp/interp5c/text_fix/pXXXX.json：
  {"page":48,"lines":{"<行号>":"<校后文本>"},"extra":[...],"raw":"..."}

用法：python tools/util/fix_pages5_text.py
"""
import io
import json
import os
import re
import sys
import time

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
import vlm  # noqa

OUT = 'data/tmp/interp5c/text_fix'
os.makedirs(OUT, exist_ok=True)
PAGES = [48, 236, 718, 875, 957]

idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
ocr = {}
for l in io.open('data/ocr.jsonl', encoding='utf-8'):
    if l.strip():
        r = json.loads(l)
        ocr[r['page']] = r
vlm_pages = {}
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    vlm_pages[r['file']] = r.get('vlm') or {}


def norm_box(b):
    a, b2, c, d = [float(v) for v in b]
    return (a, b2, c, d) if (c > a and d > b2 and a < 600) else (a, b2, a + c, b2 + d)


PROMPT = """这是一张漫画页。请把图中**所有文字**（对白气泡、旁白框、拟声词）逐条抄录出来。

我会给你一份 OCR 参考行（行号 + 文字 + 所在格），OCR 可能有错字/漏字，请**以图片为准**修正：
1. 参考行里每一条都要输出，行号沿用我给的那个 no，text 填你从图上看到的**原文**（看不清就照抄 OCR 的）。
2. OCR 漏掉的文字，用 no=null 追加到 extra 里。
3. 顺序按阅读顺序（从上到下、从左到右）。
4. 只输出 JSON，格式：{{"lines":[{{"no":行号,"text":"文字"}}],"extra":[{{"text":"漏掉的文字"}}]}}

OCR 参考行：
{rows}
"""

t0 = time.time()
summary = []
for pg in PAGES:
    rec = ocr.get(pg) or {}
    file = idx[pg]['file']
    vp = vlm_pages.get(file) or {}
    panel_boxes = []
    for p in vp.get('panels') or []:
        bb = p.get('bbox') or p.get('box')
        if bb:
            x, y, w, h = [float(v) for v in bb]
            panel_boxes.append((str(p.get('id')), x, y, w, h))
    rows = []
    for i, ln in enumerate(rec.get('lines') or []):
        t = (ln.get('text') or '').strip()
        if not t:
            continue
        x0, y0, x1, y1 = norm_box(ln.get('norm') or ln.get('box') or [0, 0, 0, 0])
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        gid = ''
        for pid, x, y, w, h in panel_boxes:
            if x <= cx <= x + w and y <= cy <= y + h:
                gid = pid
                break
        rows.append('%d\t格%s\t%s' % (i, gid or '?', t))
    prompt = PROMPT.format(rows='\n'.join(rows))
    try:
        txt, u = vlm.ask_img(file, prompt, max_tokens=2600, temperature=0.0, json_only=True)
    except Exception as e:
        print('p%d 调用失败: %s' % (pg, e))
        continue
    try:
        j = json.loads(txt[txt.index('{'):txt.rindex('}') + 1])
    except Exception as e:
        print('p%d JSON 解析失败: %s | %s' % (pg, e, txt[:200]))
        continue
    fixed = {}
    for x in j.get('lines') or []:
        if x.get('no') is not None and x.get('text'):
            fixed[str(x['no'])] = x['text'].strip()
    out = {'page': pg, 'file': file, 'lines': fixed,
           'extra': [e.get('text') for e in (j.get('extra') or []) if e.get('text')],
           'usage': u, 'raw': txt}
    io.open(os.path.join(OUT, 'p%04d.json' % pg), 'w', encoding='utf-8').write(
        json.dumps(out, ensure_ascii=False, indent=1))
    # 与 OCR 对比
    ocr_map = {}
    for i, ln in enumerate(rec.get('lines') or []):
        t = (ln.get('text') or '').strip()
        if t:
            ocr_map[str(i)] = t
    changed = sum(1 for k, v in fixed.items() if ocr_map.get(k) and ocr_map[k] != v)
    summary.append((pg, len(ocr_map), len(fixed), changed, len(out['extra'])))
    print('p%-4d OCR %d 行 → 抄录 %d 行，修正 %d 条，补漏 %d 条（%.0fs）'
          % (pg, len(ocr_map), len(fixed), changed, len(out['extra']), u.get('sec', 0)))

print('\n合计用时 %.0fs' % (time.time() - t0))
json.dump(summary, io.open(os.path.join(OUT, '_summary.json'), 'w', encoding='utf-8'),
          ensure_ascii=False)
