# -*- coding: utf-8 -*-
"""S6 单页结构化（v1）：VLM 看页 → panels / 人物 / 动作。

用法：
  python tools/pipeline/step03_page_vlm.py --glob "pages/v1/ch002-*/*.jpg" --limit 3
  python tools/pipeline/step03_page_vlm.py --page 30 --page 31
输出：data/pages.vlm.jsonl（追加），控制台打印摘要。
"""
import argparse
import glob
import json
import os
import re
import sys
import time

from PIL import Image


import vlm  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

IDX = os.path.join(ROOT, 'data', 'index.json')
ROSTER = os.path.join(ROOT, 'data', 'chars', 'roster.json')
OUT = os.path.join(ROOT, 'data', 'pages.vlm.jsonl')

TMP = os.path.join(ROOT, 'data', 'tmp')

PROMPT = """这是一页中文彩色漫画（《蓝溪镇》，罗小黑的世界观）。请把它读成结构化数据。

【可识别人物】（只能从这里选 name；选不到就用 "unknown_1"、"unknown_2" 等，并在 note 里描述外观）
%(names)s

【任务】按阅读顺序（自上而下、自左而右）输出每一格的 JSON：

{
  "panels": [
    {
      "id": "1",
      "bbox": [x, y, w, h],
      "shot": "特写|近景|中景|全景|远景",
      "chars": [{"name": "候选名或unknown_N", "appearance": "发型/发色/服装/显著配饰，必填", "pose": "可见姿态", "emotion": "可见表情", "conf": 0.0}],
      "action": "一句话，只写画面里看得见的动作",
      "text_in_panel": "该格内台词的大意（不必逐字）"
    }
  ],
  "page_summary": "这一页发生了什么（1-2 句，只用可见信息）",
  "flags": ["如 low_res / unclear_char / no_text 等"]
}

【硬规则】
1. bbox 用 0-1000 归一化整数，[左, 上, 宽, 高]，必须贴合格子边界。
2. 只写看得见的。禁止推测心理、动机、前情、"因为……所以……"。
3. 看不清就写 unknown，不要编；characters 的 conf 按把握度给 0-1。
4. 人物名必须是上面列表里的原文，不要自己创造称呼。
5. 每个 panel 的 shot / chars / action / text_in_panel 四个字段都必须出现，chars 里 appearance 必填；
   没有台词的格 text_in_panel 写 ""，看不出动作的写 "unknown"。
6. 只输出 JSON，不要解释。"""


def load_names():
    d = json.load(open(ROSTER, encoding='utf-8'))
    lines = []
    for c in d['chars']:
        a = c.get('anchor') or {}
        bits = [str(a.get(k)) for k in ('hair', 'eyes', 'build') if a.get(k)]
        bits += [str(x) for x in (a.get('marks') or [])]
        bits += [str(x) for x in (a.get('palette') or [])]
        lines.append('- %s｜%s｜%s' % (c['name'], c['species'], '、'.join(bits) if bits else '外观未知'))
    return '\n'.join(lines)


def upscale(path, factor=1.6, dst=None):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    if factor <= 1:
        return path
    im2 = im.resize((int(w * factor), int(h * factor)), Image.LANCZOS)
    os.makedirs(TMP, exist_ok=True)
    dst = dst or os.path.join(TMP, os.path.basename(path).replace('.jpg', '_x%d.jpg' % int(factor * 10)))
    im2.save(dst, quality=92)
    return dst


def run(path, factor=1.6, model=None):
    src = upscale(path, factor)
    prompt = PROMPT % {'names': load_names()}
    txt, usage = vlm.ask_img(src, prompt, model=model, max_tokens=3000,
                             temperature=0.05, json_only=True)
    m = re.search(r'\{.*\}', txt, re.S)
    data = None
    if m:
        try:
            data = json.loads(m.group(0))
        except Exception:
            try:
                from json_repair import repair_json
                fixed = repair_json(m.group(0), return_objects=True)
                if isinstance(fixed, dict):
                    data = fixed
                    data.setdefault('flags', []).append('json_repaired')
            except Exception:
                pass
    if data is None:
        data = {'panels': [], 'page_summary': '', 'flags': ['json_parse_failed'],
                'raw': txt[:800]}
    return data, usage


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--glob')
    ap.add_argument('--page', type=int, action='append')
    ap.add_argument('--limit', type=int, default=3)
    ap.add_argument('--factor', type=float, default=1.6)
    ap.add_argument('--model')
    a = ap.parse_args()

    idx = json.load(open(IDX, encoding='utf-8'))
    by_page = {e['page']: e for e in idx['entries']}
    targets = []
    if a.page:
        targets = [os.path.join(ROOT, by_page[p]['file']) for p in a.page]
    elif a.glob:
        targets = sorted(glob.glob(os.path.join(ROOT, a.glob)))[:a.limit]
    if not targets:
        raise SystemExit('没有目标页')

    tot_in = tot_out = 0
    for p in targets:
        t0 = time.time()
        data, u = run(p, a.factor, a.model)
        tot_in += u['prompt'] or 0
        tot_out += u['completion'] or 0
        rec = {'file': os.path.relpath(p, ROOT).replace('\\', '/'),
               'vlm': data, 'usage': u, 'wall': round(time.time() - t0, 1)}
        with open(OUT, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
        panels = data.get('panels') or []
        names = [c.get('name') for pn in panels for c in (pn.get('chars') or [])]
        print('--- %s  panels=%d chars=%s  %.1fs  tok=%s/%s'
              % (os.path.basename(p), len(panels), names, u['sec'], u['prompt'], u['completion']))
        for pn in panels:
            print('   [%s] %s | %s | %s' % (pn.get('id'), pn.get('shot'),
                                            (pn.get('action') or '')[:50],
                                            (pn.get('text_in_panel') or '')[:40]))
        print('   summary:', (data.get('page_summary') or '')[:90])
    print('== 合计 token in/out: %d/%d' % (tot_in, tot_out))


if __name__ == '__main__':
    main()
