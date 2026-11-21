# -*- coding: utf-8 -*-
"""S6 变体：带参照图（人物关系图）的逐页识别。

思路：不靠模型记忆名字，而是把整张带标注的人物关系图当参照图，
和漫画页一起送进去，让它在「看着像」的基础上做选择。
"""
import argparse
import json
import os
import re
import sys
import time

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vlm  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHART = os.path.join(ROOT, 'src', 'cast_luoxiaohei.png')
IDX = os.path.join(ROOT, 'data', 'index.json')
OUT = os.path.join(ROOT, 'data', 'pages.vlm2.jsonl')
TMP = os.path.join(ROOT, 'data', 'tmp')

PROMPT = """第 1 张图是《罗小黑》的人物关系图（带名字标注，角色全是立绘）。
第 2 张图是漫画《蓝溪镇》的一页（同一世界观，但是过去的年代，画风与服装不同，且多数人物在关系图里没有）。

请【对照第 1 张图】，把第 2 张图读成结构化数据。

{
  "panels": [
    {"id": "1", "bbox": [x,y,w,h], "shot": "特写|近景|中景|全景|远景",
     "chars": [{"name": "关系图里的名字 或 unknown_N",
                "appearance": "发型/发色/服装/显著配饰（必填）",
                "pose": "可见姿态", "emotion": "可见表情",
                "match_basis": "凭哪个特征对上的 / 为什么没对上",
                "conf": 0.0}],
     "action": "只写看得见的动作", "text_in_panel": "台词大意"}
  ],
  "page_summary": "1-2 句，只用可见信息",
  "flags": ["low_res" 等]
}

【规则】
1. 只有「发型 + 服装 + 显著特征」三项都能对上时，才允许写关系图里的真名；否则写 unknown_N。
2. match_basis 必填：写清是靠什么对上的（如「黑长发+灰绿道袍+高瘦」），或写「无匹配」。
3. 年代不同、服装不同时不要硬套；宁可 unknown。
4. 禁止推测动机、心理、前情。
5. 只输出 JSON。"""


def upscale(path, factor=1.6):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    os.makedirs(TMP, exist_ok=True)
    dst = os.path.join(TMP, os.path.basename(path).replace('.jpg', '_r%d.jpg' % int(factor * 10)))
    im.resize((int(w * factor), int(h * factor)), Image.LANCZOS).save(dst, quality=92)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--page', type=int, action='append', required=True)
    a = ap.parse_args()

    idx = json.load(open(IDX, encoding='utf-8'))
    by_page = {e['page']: e for e in idx['entries']}
    for p in a.page:
        e = by_page[p]
        src = upscale(os.path.join(ROOT, e['file']))
        t0 = time.time()
        txt, u = vlm.ask_imgs([CHART, src], PROMPT, max_tokens=2000,
                              temperature=0.05, json_only=True)
        m = re.search(r'\{.*\}', txt, re.S)
        data = json.loads(m.group(0)) if m else {'raw': txt}
        rec = {'page': p, 'file': e['file'], 'chapter': e['chapter'],
               'vlm': data, 'usage': u, 'wall': round(time.time() - t0, 1)}
        with open(OUT, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
        print('--- p%d %s | tok %s/%s | %.1fs' % (p, e['chapter'], u['prompt'], u['completion'], u['sec']))
        for pn in data.get('panels') or []:
            for c in pn.get('chars') or []:
                print('   [%s] %-10s conf=%.2f  %-22s | %s' % (
                    pn.get('id'), c.get('name'), c.get('conf') or 0,
                    (c.get('appearance') or '')[:22], (c.get('match_basis') or '')[:40]))


if __name__ == '__main__':
    sys.exit(main())
