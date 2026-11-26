# -*- coding: utf-8 -*-
"""P0 试点缩小版：5 页（五个角色各一页）跑 C 层联合判定 + D 层身份链接。
输出：每页的 panel 裁图、VLM 判定 JSON、SigLIP 身份链接、抽检接触印像。
"""
import inspect
import io
import json
import os
import sys
from collections import defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
sys.path.insert(0, os.path.join(os.getcwd(), 'tools', 'pipeline'))
OUT = 'data/tmp/pilot5'
os.makedirs(OUT, exist_ok=True)

try:
    import vlm
except Exception as e:
    raise SystemExit('vlm 模块不可用: %s' % e)
print('DASHSCOPE_API_KEY 已设置：%s' % bool(os.environ.get('DASHSCOPE_API_KEY')))
if not os.environ.get('DASHSCOPE_API_KEY'):
    raise SystemExit('缺少 DASHSCOPE_API_KEY，VLM 调用无法进行')

T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ocr_pages, file_page = {}, {}
for line in io.open('data/ocr.jsonl', encoding='utf-8'):
    r = json.loads(line)
    ocr_pages[r['page']] = r
    file_page[r['file']] = r['page']
vlm_pages = {}
for line in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(line)
    vlm_pages[r['file']] = r.get('vlm') or {}

# ---- 选 5 页：五个角色各取其页面中"格+文字"最多的一页 ----
def panel_bubbles(pg, panels):
    rec = ocr_pages.get(pg) or {}
    lines = rec.get('lines', [])
    cnt = 0
    for pn in panels:
        b = pn.get('bbox')
        if not b:
            continue
        x0, y0, x1, y1 = b
        for ln in lines:
            bb = ln.get('norm') or ln.get('box')
            if not bb:
                continue
            a, c, d, e = bb
            if c > a and d > c and e > d:
                bx0, by0, bx1, by1 = a, c, d, e
            else:
                bx0, by0, bx1, by1 = a, c, a + d, c + e
            cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
            if x0 <= cx <= x1 and y0 <= cy <= y1:
                cnt += 1
    return cnt

picked = []
for person in ['老君', '清凝', '无限', '玄离', '明王']:
    best = None
    for e in T['person'][person]['entries']:
        pg = e.get('page')
        if not isinstance(pg, int):
            continue
        f = next((ff for ff, p in file_page.items() if p == pg), None)
        if not f or f not in vlm_pages:
            continue
        panels = vlm_pages[f].get('panels') or []
        if not panels:
            continue
        nb = panel_bubbles(pg, panels)
        if nb == 0:
            continue
        # 该页该角色的头图数
        nh = sum(1 for x in T['person'][person]['entries'] if x.get('page') == pg)
        key = (nb, nh)
        if best is None or key > best[0]:
            best = (key, pg, f, panels)
    if best:
        picked.append((person,) + best[1:])
        print('选页：%-4s p%04d  文字行 %d ｜该角色头图 %d'
              % (person, best[1], best[0][0], best[0][1]))

# ---- 裁格图 ----
from PIL import Image

def crop_panels(f, panels, tag):
    im = Image.open(f).convert('RGB')
    W, H = im.size
    paths = []
    for i, pn in enumerate(panels, 1):
        b = pn.get('bbox')
        if not b:
            continue
        x0, y0, x1, y1 = b
        if not (x1 > x0 and y1 > y0):
            continue
        box = (max(0, int(x0 / 1000 * W)), max(0, int(y0 / 1000 * H)),
               min(W, int(x1 / 1000 * W)), min(H, int(y1 / 1000 * H)))
        if box[2] - box[0] < 20 or box[3] - box[1] < 20:
            continue
        p = os.path.join(OUT, '%s_panel%d.jpg' % (tag, i))
        im.crop(box).save(p, quality=92)
        paths.append(p)
    return paths

jobs = []
for person, pg, f, panels in picked:
    tag = '%s_p%04d' % (person, pg)
    im = Image.open(f).convert('RGB')
    W, H = im.size
    crops = crop_panels(f, panels, tag)
    rec = ocr_pages.get(pg) or {}
    lines = rec.get('lines', [])
    panel_text = defaultdict(list)
    for pn in panels:
        b = pn.get('bbox')
        if not b:
            continue
        x0, y0, x1, y1 = b
        for ln in lines:
            bb = ln.get('norm') or ln.get('box')
            if not bb:
                continue
            a, c, d, e = bb
            if c > a and d > c and e > d:
                bx0, by0, bx1, by1 = a, c, d, e
            else:
                bx0, by0, bx1, by1 = a, c, a + d, c + e
            cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
            if x0 <= cx <= x1 and y0 <= cy <= y1:
                panel_text[pn.get('id')].append(ln.get('text', ''))
    jobs.append({'person_focus': person, 'page': pg, 'file': f,
                 'panels': panels, 'panel_text': {k: v for k, v in panel_text.items()},
                 'crops': crops, 'tag': tag})

json.dump([{k: v for k, v in j.items() if k != 'panels'} for j in jobs],
          io.open(os.path.join(OUT, 'jobs.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n裁图完成：%d 页，共 %d 个 panel 裁图' % (len(jobs), sum(len(j['crops']) for j in jobs)))

# ---- 联合判定 ----
PROMPT = """你是漫画分镜标注员。下面给你同一页的 %d 个分格裁图（按顺序，编号 1..%d）。
每格我还给你：格内的原文台词（OCR，可能有错字）、VLM 先前给出的人物 appearance/pose/emotion 列表。

请对每一格输出：
1) place: 场景地点；time: 白天/夜/黄昏等
2) people: 画面里每个人的 {ref(沿用给定 ref 或新起)、bbox(该人在**这一格裁图**内的坐标，0-1000 归一化，左上角为原点)、action(此刻动作)、emotion}
3) lines: 每句台词的 text 与 speaker_ref（谁在说；若这句是旁白/字幕而非人物台词，speaker_ref 写 "NARRATION"）
4) events: 事件三元组 [subject, action, object, place]
5) 画面与台词冲突时在 notes 里说明

只输出 JSON，格式：
{"panels":[{"panel":1,"place":"","time":"","people":[],"lines":[],"events":[],"notes":""}]}
"""

results = []
for j in jobs:
    n = len(j['crops'])
    if not n:
        continue
    ctx = []
    for i, pn in enumerate(j['panels'], 1):
        if not pn.get('bbox'):
            continue
        chars = pn.get('chars') or []
        ctx.append('【格 %d】景别=%s 已有动作=%s\n  台词: %s\n  人物: %s' % (
            i, pn.get('shot'), (pn.get('action') or '')[:60],
            ' / '.join(j['panel_text'].get(pn.get('id'), []))[:200] or '（无）',
            '；'.join('%s(%s|%s|%s)' % (c.get('name'), (c.get('appearance') or '')[:26],
                                      (c.get('pose') or '')[:18], (c.get('emotion') or '')[:12])
                      for c in chars) or '（无）'))
    prompt = (PROMPT % (n, n)) + '\n' + '\n'.join(ctx)
    try:
        sig = inspect.signature(vlm.ask_imgs)
        kw = {}
        for k in ['model', 'max_tokens', 'temperature', 'json_only']:
            if k in sig.parameters:
                kw[k] = {'model': None, 'max_tokens': 3000, 'temperature': 0.1,
                         'json_only': True}[k]
        txt, usage = vlm.ask_imgs(j['crops'], prompt, **kw)
    except Exception as e:
        print('  ! %s 调用失败: %s' % (j['tag'], e))
        continue
    try:
        data = json.loads(txt)
    except Exception:
        try:
            data = json.loads(txt[txt.index('{'):txt.rindex('}') + 1])
        except Exception:
            print('  ! %s 返回不是 JSON: %s' % (j['tag'], txt[:200]))
            continue
    j['vlm'] = data
    print('  %s ✓ 面板 %d ｜ usage=%s' % (j['tag'], len(data.get('panels') or []), usage))
    results.append({'tag': j['tag'], 'page': j['page'], 'focus': j['person_focus'],
                    'file': j['file'], 'crops': j['crops'],
                    'panels_meta': [{'id': p.get('id'), 'bbox': p.get('bbox'),
                                     'shot': p.get('shot'), 'action': p.get('action'),
                                     'chars': p.get('chars'),
                                     'text': j['panel_text'].get(p.get('id'), [])}
                                    for p in j['panels'] if p.get('bbox')],
                    'vlm': data, 'usage': usage})

json.dump(results, io.open(os.path.join(OUT, 'vlm_results.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n写出 %s/vlm_results.json（%d 页）' % (OUT, len(results)))
