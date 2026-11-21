# -*- coding: utf-8 -*-
"""有种子图的人物检索：先用一页定「这个人的头」，再用这张脸去后续页里找。

用法：
  python tools/s2_face_seed.py --seed-page 17 --pages 18,19,20
输出：data/tmp/faces/*.jpg + 控制台 bbox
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
FACES = os.path.join(TMP, 'faces')

SEED_PROMPT = """这一页是中文漫画。画面中有一位**扎双马尾（或双丸子）、穿浅色无袖上衣的少女**，她是本页的主角之一。

请：
1. 给出她**头部**（含头发，不含肩膀以下）的外接框，0-1000 归一化 [左,上,宽,高]；
2. 若她本页出现多次（多格），每次各给一条；
3. 另外描述她的外观：发色、发型、瞳色、服装主色、显著配饰。

输出 JSON：
{"faces":[{"bbox":[x,y,w,h],"appearance":"...","conf":0.0}]}"""

FIND_PROMPT = """第 1 张图是一个人的头部特写（参照）。
第 2 张图是一页中文漫画。

请在第 2 张图里找到**同一个人**（对照发型、发色、瞳色、脸型、配饰；注意漫画里会有不同角度和表情）。
给出她在整页中的头部外接框（0-1000 归一化，[左,上,宽,高]）；出现多次就多条；找不到就返回空数组。

输出 JSON：
{"faces":[{"bbox":[x,y,w,h],"conf":0.0,"basis":"凭什么认为同一个人"}]}

规则：只输出 JSON；不要因为「都是女的」就硬匹配。"""


def load(page):
    idx = json.load(open(IDX, encoding='utf-8'))
    e = {x['page']: x for x in idx['entries']}[page]
    return e, os.path.join(ROOT, e['file'])


def crop(im, bbox, pad=0.25):
    W, H = im.size
    x, y, w, h = bbox
    x0 = max(0, int((x / 1000 - pad * w / 1000) * W))
    y0 = max(0, int((y / 1000 - pad * h / 1000) * H))
    x1 = min(W, int((x / 1000 + w / 1000 + pad * w / 1000) * W))
    y1 = min(H, int((y / 1000 + h / 1000 + pad * h / 1000) * H))
    return im.crop((x0, y0, x1, y1)), (x0, y0, x1, y1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed-page', type=int, required=True)
    ap.add_argument('--pages', required=True)
    a = ap.parse_args()
    os.makedirs(FACES, exist_ok=True)

    e, p = load(a.seed_page)
    im = Image.open(p).convert('RGB')
    big = os.path.join(TMP, 'seed_%d.jpg' % a.seed_page)
    im.resize((int(im.size[0] * 1.8), int(im.size[1] * 1.8)), Image.LANCZOS).save(big, quality=93)
    txt, u = vlm.ask_img(big, SEED_PROMPT, max_tokens=900, temperature=0.05, json_only=True)
    data = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
    faces = data.get('faces') or []
    print('seed p%d 头部候选 %d | tok %s/%s' % (a.seed_page, len(faces), u['prompt'], u['completion']))
    if not faces:
        raise SystemExit('种子页没找到头部')

    # 选最大的那个当头图
    faces.sort(key=lambda f: -(f['bbox'][2] * f['bbox'][3]))
    seed_bbox = faces[0]['bbox']
    print('  seed appearance:', faces[0].get('appearance'))
    head, _ = crop(im, seed_bbox, pad=0.12)
    seed_path = os.path.join(FACES, 'seed_p%d.jpg' % a.seed_page)
    head.save(seed_path, quality=93)
    print('  seed head ->', seed_path, head.size)

    ann = im.copy()
    d = ImageDraw.Draw(ann)
    x, y, w, h = seed_bbox
    d.rectangle([x / 1000 * im.size[0], y / 1000 * im.size[1],
                 (x + w) / 1000 * im.size[0], (y + h) / 1000 * im.size[1]],
                outline=(255, 30, 30), width=3)
    ann.save(os.path.join(TMP, 'seed_annot_%d.jpg' % a.seed_page), quality=92)

    for pnum in [int(x) for x in a.pages.split(',') if x.strip()]:
        e2, p2 = load(pnum)
        im2 = Image.open(p2).convert('RGB')
        big2 = os.path.join(TMP, 'find_%d.jpg' % pnum)
        im2.resize((int(im2.size[0] * 1.6), int(im2.size[1] * 1.6)), Image.LANCZOS).save(big2, quality=93)
        txt2, u2 = vlm.ask_imgs([seed_path, big2], FIND_PROMPT, max_tokens=800,
                                temperature=0.05, json_only=True)
        try:
            d2 = json.loads(re.search(r'\{.*\}', txt2, re.S).group(0))
        except Exception:
            print('p%d 解析失败' % pnum, txt2[:120])
            continue
        hits = d2.get('faces') or []
        print('p%d 命中 %d | tok %s/%s' % (pnum, len(hits), u2['prompt'], u2['completion']))
        ann2 = im2.copy()
        dr = ImageDraw.Draw(ann2)
        for k, f in enumerate(hits, 1):
            bb = f['bbox']
            box = [bb[0] / 1000 * im2.size[0], bb[1] / 1000 * im2.size[1],
                   (bb[0] + bb[2]) / 1000 * im2.size[0], (bb[1] + bb[3]) / 1000 * im2.size[1]]
            dr.rectangle(box, outline=(40, 200, 90), width=3)
            dr.text((box[0] + 2, max(0, box[1] - 12)), '%.2f' % (f.get('conf') or 0), fill=(20, 140, 60))
            hc, _ = crop(im2, bb, pad=0.12)
            hc.save(os.path.join(FACES, 'p%d_%d.jpg' % (pnum, k)), quality=93)
        ann2.save(os.path.join(TMP, 'find_annot_%d.jpg' % pnum), quality=92)
        print('  ->', os.path.join(TMP, 'find_annot_%d.jpg' % pnum))


if __name__ == '__main__':
    sys.exit(main())
