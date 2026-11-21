# -*- coding: utf-8 -*-
"""S2b 从书页里裁人物：让 VLM 给出「每个角色在整页上的框」，用于建库/点名。

产物：
  data/tmp/annot_p{page}.jpg    画了框的整页（人工核对用）
  data/tmp/crops/p{page}_{i}.jpg 单个人物裁图
"""
import argparse
import json
import os
import re
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vlm  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, 'data', 'index.json')
TMP = os.path.join(ROOT, 'data', 'tmp')
CROPS = os.path.join(TMP, 'crops')

PROMPT = """这一页是中文漫画。请找出页面中出现的**每一个人物（含只露半个身子、背影、群像里能分辨的个体）**，给出外接框。

输出 JSON：
{"chars":[
  {"i":1,"bbox":[x,y,w,h],
   "appearance":"发型/发色/服装/显著配饰（必填，越具体越好）",
   "pose":"姿态","face_visible":true,
   "is_crowd":false}
]}

规则：
1. bbox 用 0-1000 归一化，[左,上,宽,高]，要框住这个人的身体（含头发），不要框到台词气泡或背景。
2. 同一个人在一页里出现多次（分格），每次单独输出一条。
3. 群像里认不出个体的，整片人群输出一条并把 is_crowd 设为 true。
4. appearance 只写看得见的，不写性格、身份、名字。
5. 只输出 JSON。"""


def upscale(path, factor=1.6):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    os.makedirs(TMP, exist_ok=True)
    dst = os.path.join(TMP, os.path.basename(path).replace('.jpg', '_c%d.jpg' % int(factor * 10)))
    im.resize((int(w * factor), int(h * factor)), Image.LANCZOS).save(dst, quality=92)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--page', type=int, action='append', required=True)
    a = ap.parse_args()

    os.makedirs(CROPS, exist_ok=True)
    idx = json.load(open(IDX, encoding='utf-8'))
    by_page = {e['page']: e for e in idx['entries']}

    for p in a.page:
        e = by_page[p]
        src = upscale(os.path.join(ROOT, e['file']))
        txt, u = vlm.ask_img(src, PROMPT, max_tokens=2500, temperature=0.05, json_only=True)
        m = re.search(r'\{.*\}', txt, re.S)
        try:
            data = json.loads(m.group(0))
        except Exception:
            print('p%d JSON 解析失败' % p, txt[:200])
            continue
        chars = data.get('chars') or []
        im = Image.open(os.path.join(ROOT, e['file'])).convert('RGB')
        W, H = im.size
        ann = im.copy()
        d = ImageDraw.Draw(ann)
        for k, c in enumerate(chars, 1):
            bb = c.get('bbox')
            if not bb or len(bb) != 4:
                continue
            x, y, w, h = bb
            box = (int(x / 1000 * W), int(y / 1000 * H),
                   int((x + w) / 1000 * W), int((y + h) / 1000 * H))
            d.rectangle(box, outline=(255, 40, 40), width=2)
            d.text((box[0] + 3, max(0, box[1] - 11)), str(c.get('i') or k), fill=(255, 40, 40))
            px = 8
            crop = im.crop((max(0, box[0] - px), max(0, box[1] - px),
                            min(W, box[2] + px), min(H, box[3] + px)))
            if crop.size[0] >= 24 and crop.size[1] >= 24:
                crop.save(os.path.join(CROPS, 'p%04d_%02d.jpg' % (p, k)), quality=93)
        ann.save(os.path.join(TMP, 'annot_p%04d.jpg' % p), quality=92)
        with open(os.path.join(ROOT, 'data', 'chars.crops.jsonl'), 'a', encoding='utf-8') as lf:
            for k, c in enumerate(chars, 1):
                lf.write(json.dumps({'page': p, 'chapter': e['chapter'], 'i': k,
                                     'bbox': c.get('bbox'), 'appearance': c.get('appearance'),
                                     'pose': c.get('pose'), 'is_crowd': c.get('is_crowd'),
                                     'crop': 'data/tmp/crops/p%04d_%02d.jpg' % (p, k)},
                                    ensure_ascii=False) + '\n')
        print('p%d chars=%d tok=%s/%s -> %s' % (p, len(chars), u['prompt'], u['completion'],
                                                os.path.join(TMP, 'annot_p%04d.jpg' % p)))
        for c in chars[:8]:
            print('   %-3s %-3s %s' % (c.get('i'), '群像' if c.get('is_crowd') else '',
                                       (c.get('appearance') or '')[:60]))


if __name__ == '__main__':
    sys.exit(main())
