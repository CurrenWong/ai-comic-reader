# -*- coding: utf-8 -*-
"""台词精校 v2：让 VLM 一次性输出「气泡 → 覆盖的 OCR 行号 + 正确原文」。

这样一次调用同时解决两件事：
  1. 文本纠错（OCR 乱码 → 原文）
  2. 气泡归并与行号映射（同一气泡的碎片行合成一条，气泡文本对应到确切行号）
说话人随后由 C 层按行号继承（气泡内第一行有说话人的行）。

输出：data/tmp/interp5c/text_fix/bubbles.json
  {页: [{"panel":"格1","nos":[0,2],"text":"站娘有对象了吗？","speaker":"p1"}]}
"""
import io
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
import vlm  # noqa

OUT = 'data/tmp/interp5c/text_fix/bubbles.json'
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
C = json.load(io.open('data/tmp/interp5c/c_layer.json', encoding='utf-8'))


def norm_box(b):
    a, b2, c, d = [float(v) for v in b]
    return (a, b2, c, d) if (c > a and d > b2 and a < 600) else (a, b2, a + c, b2 + d)


PROMPT = """这是一页漫画。我给你一份 OCR 参考行（行号 no、所在格、位置百分比、文字，OCR 有错字和断行）。

请把它整理成**气泡清单**：
1. 属于同一个气泡的断行要合并成一条，nos 列出它覆盖的所有 no（按 no 升序）；text 填你从图上读到的**完整原文**（以图片为准，修正 OCR 错字）。
2. OCR 漏掉的气泡也要列出，nos 给空数组 []。
3. panel 填气泡所在格号（如"格3"）；位置用"左/中/右"标注气泡大致横向位置。
4. 按阅读顺序排列。只输出 JSON：{{"bubbles":[{{"panel":"格1","pos":"左","nos":[0,2],"text":"..."}}]}}

参考行：
{rows}
"""

t0 = time.time()
out_all = {}
for pg in PAGES:
    rec = ocr.get(pg) or {}
    file = idx[pg]['file']
    vp = vlm_pages.get(file) or {}
    panel_boxes = []
    for p in vp.get('panels') or []:
        bb = p.get('bbox') or p.get('box')
        if bb:
            x, y, w, h = [float(v) for v in bb]
            panel_boxes.append(('格' + str(p.get('id')), x, y, w, h))
    rows, meta = [], {}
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
        rows.append('%d\t%s\tx=%d%%\ty=%d%%\t%s' % (i, gid or '?', int(cx / 5.18), int(cy / 7.51), t))
        meta[i] = {'panel': gid, 'cx': cx, 'cy': cy, 'text': t}
    prompt = PROMPT.format(rows='\n'.join(rows))
    try:
        txt, u = vlm.ask_img(file, prompt, max_tokens=3000, temperature=0.0, json_only=True)
        j = json.loads(txt[txt.index('{'):txt.rindex('}') + 1])
    except Exception as e:
        print('p%d 失败: %s' % (pg, e))
        continue
    spk = {l['no']: l.get('speaker') for l in (C[str(pg)].get('lines') or [])}
    bubbles = []
    covered = set()
    for b in j.get('bubbles') or []:
        nos = [int(x) for x in (b.get('nos') or []) if int(x) in meta]
        covered.update(nos)
        ss = [spk.get(n) for n in nos if spk.get(n) and spk.get(n) != 'NARRATION']
        if ss:
            speaker = ss[0]
        elif nos and all(spk.get(n) == 'NARRATION' for n in nos):
            speaker = 'NARRATION'
        else:
            speaker = None
        bubbles.append({'panel': b.get('panel') or '—', 'pos': b.get('pos') or '',
                        'nos': nos, 'text': (b.get('text') or '').strip(), 'speaker': speaker})
    missing = [i for i in meta if i not in covered]
    for i in missing:
        bubbles.append({'panel': meta[i]['panel'] or '—', 'pos': '',
                        'nos': [i], 'text': meta[i]['text'], 'speaker': spk.get(i)})
    out_all[str(pg)] = bubbles
    print('p%-4d 气泡 %d 条（模型 %d + 未覆盖 OCR 行 %d）｜%.0fs'
          % (pg, len(bubbles), len(j.get('bubbles') or []), len(missing), u.get('sec', 0)))
    for b in bubbles[:8]:
        print('    %-5s %-3s [%s] %s' % (b['panel'], b['pos'], b['speaker'] or '—', b['text'][:34]))

io.open(OUT, 'w', encoding='utf-8').write(json.dumps(out_all, ensure_ascii=False, indent=1))
print('\n合计 %.0fs → %s' % (time.time() - t0, OUT))
