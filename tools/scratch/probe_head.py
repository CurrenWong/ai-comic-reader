# -*- coding: utf-8 -*-
"""测试：在「单格裁图」里让模型给头部框，精度是否够用。

整页问头 → 一律退化成整格；单格问头 → 图小、目标单一，理论上更准。
"""
import json
import os
import re
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import vlm  # noqa: E402

PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
TMP = os.path.join(ROOT, 'data', 'tmp')
PROMPT = """这是一格漫画。请给出画面中**每个可见人物的头部**外接框（含头发，不含身体）。

坐标用 0-1000 归一化，相对这张图：[左, 上, 宽, 高]。

输出 JSON：
{"heads":[{"bbox":[x,y,w,h],"desc":"发型+发色+配饰，用于辨认","conf":0.0}]}

规则：
1. 只框头，不要框台词气泡、不要框整格。
2. 侧脸、背影也照框；太小的远景人物可略过。
3. 只输出 JSON。"""


def main():
    targets = [(19, '3'), (222, '1'), (226, '2')]
    rows = {json.loads(l)['page']: json.loads(l)
            for l in open(PANELS, encoding='utf-8')}
    for page, pid in targets:
        r = rows.get(page)
        if not r:
            print('skip', page)
            continue
        pn = next((p for p in r['panels'] if str(p.get('id')) == pid), None)
        if not pn or not pn.get('bbox'):
            print('no panel', page, pid)
            continue
        im = Image.open(os.path.join(ROOT, r['file'])).convert('RGB')
        W, H = im.size
        x, y, w, h = pn['bbox']
        box = (int(x / 1000 * W), int(y / 1000 * H),
               int((x + w) / 1000 * W), int((y + h) / 1000 * H))
        crop = im.crop(box)
        big = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
        os.makedirs(TMP, exist_ok=True)
        cp = os.path.join(TMP, 'panel_p%d_%s.jpg' % (page, pid))
        big.save(cp, quality=94)

        txt, u = vlm.ask_img(cp, PROMPT, max_tokens=900, temperature=0.02, json_only=True)
        try:
            data = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
        except Exception:
            print('p%d JSON fail' % page, txt[:120])
            continue
        heads = data.get('heads') or []
        ann = big.copy()
        d = ImageDraw.Draw(ann)
        for i, hd in enumerate(heads, 1):
            bb = hd['bbox']
            x0, y0 = bb[0] / 1000 * big.size[0], bb[1] / 1000 * big.size[1]
            x1, y1 = (bb[0] + bb[2]) / 1000 * big.size[0], (bb[1] + bb[3]) / 1000 * big.size[1]
            d.rectangle([x0, y0, x1, y1], outline=(255, 40, 40), width=2)
            d.text((x0 + 2, y0 + 2), str(i), fill=(255, 40, 40))
        ap = os.path.join(TMP, 'heads_p%d_%s.jpg' % (page, pid))
        ann.save(ap, quality=92)
        print('p%d 格%s heads=%d -> %s' % (page, pid, len(heads), ap))
        for hd in heads:
            print('    %s | %s' % (hd.get('bbox'), (hd.get('desc') or '')[:40]))


if __name__ == '__main__':
    main()
