# -*- coding: utf-8 -*-
"""S2c 从格子切出人头，建立「脸级」图鉴基础。

为什么在单格里问头：整页问头会退化成整格；单格图小、目标单一，框基本可用（已实测）。

产物：
  chars/heads/p0019_3_1.jpg        头部裁图（3× 放大）
  data/heads.jsonl                 索引：page / panel / i / bbox(页坐标) / desc / 文件
"""
import argparse
import json
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.join(ROOT_DIR := os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))), 'tools'))
import vlm  # noqa: E402

ROOT = ROOT_DIR
PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
OUT = os.path.join(ROOT, 'data', 'heads.jsonl')
HEADS = os.path.join(ROOT, 'chars', 'heads')

PROMPT = """这是一格漫画。请给出画面中**每个可见人物的头部**外接框（含头发，不含身体）。

坐标用 0-1000 归一化，相对这张图：[左, 上, 宽, 高]。

输出 JSON：
{"heads":[{"bbox":[x,y,w,h],"desc":"发型+发色+瞳色+显著配饰，用于辨认","conf":0.0}]}

规则：
1. 只框头，不要框台词气泡、不要框整格。
2. 侧脸、背影也照框；远景里过小的人物可跳过。
3. 只输出 JSON。"""


def ask_heads(img_path):
    txt, u = vlm.ask_img(img_path, PROMPT, max_tokens=900, temperature=0.02, json_only=True)
    m = re.search(r'\{.*\}', txt, re.S)
    if not m:
        return {'heads': []}, u
    try:
        return json.loads(m.group(0)), u
    except Exception:
        try:
            from json_repair import repair_json
            v = repair_json(m.group(0), return_objects=True)
            return (v if isinstance(v, dict) else {'heads': []}), u
        except Exception:
            return {'heads': []}, u


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter')
    ap.add_argument('--page', type=int, action='append')
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()

    os.makedirs(HEADS, exist_ok=True)
    rows = [json.loads(l) for l in open(PANELS, encoding='utf-8')]
    if a.chapter:
        rows = [r for r in rows if a.chapter in r['chapter']]
    if a.page:
        rows = [r for r in rows if r['page'] in set(a.page)]
    if a.limit:
        rows = rows[:a.limit]

    done = set()
    if os.path.exists(OUT):
        for l in open(OUT, encoding='utf-8'):
            try:
                done.add(json.loads(l)['key'])
            except Exception:
                pass

    n_head = 0
    with open(OUT, 'a', encoding='utf-8') as f:
        for r in rows:
            im = Image.open(os.path.join(ROOT, r['file'])).convert('RGB')
            W, H = im.size
            for pn in r['panels']:
                key = '%d_%s' % (r['page'], pn.get('id'))
                if key in done or not pn.get('bbox'):
                    continue
                x, y, w, h = pn['bbox']
                box = (int(x / 1000 * W), int(y / 1000 * H),
                       int((x + w) / 1000 * W), int((y + h) / 1000 * H))
                if box[2] - box[0] < 40 or box[3] - box[1] < 40:
                    continue
                crop = im.crop(box)
                big = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
                tmp = os.path.join(ROOT, 'data', 'tmp', 'p%d_%s.jpg' % (r['page'], pn.get('id')))
                os.makedirs(os.path.dirname(tmp), exist_ok=True)
                big.save(tmp, quality=94)

                data, u = ask_heads(tmp)
                heads = data.get('heads') or []
                rec = {'key': key, 'page': r['page'], 'panel': pn.get('id'),
                       'chapter': r['chapter'], 'heads': []}
                for i, hd in enumerate(heads, 1):
                    bb = hd.get('bbox') or []
                    if len(bb) != 4 or bb[2] < 20 or bb[3] < 20:
                        continue
                    # 格子坐标 → 放大图坐标
                    hx0 = bb[0] / 1000 * big.size[0]
                    hy0 = bb[1] / 1000 * big.size[1]
                    hx1 = (bb[0] + bb[2]) / 1000 * big.size[0]
                    hy1 = (bb[1] + bb[3]) / 1000 * big.size[1]
                    hc = big.crop((int(hx0), int(hy0), int(hx1), int(hy1)))
                    fn = 'p%04d_%s_%d.jpg' % (r['page'], pn.get('id'), i)
                    fp = os.path.join(HEADS, fn)
                    hc.save(fp, quality=93)
                    # 折算回整页坐标，便于回溯
                    px = x + bb[0] / 1000 * w
                    py = y + bb[1] / 1000 * h
                    rec['heads'].append({
                        'i': i, 'bbox_in_panel': bb,
                        'page_box': [round(px, 1), round(py, 1),
                                     round(bb[2] / 1000 * w, 1), round(bb[3] / 1000 * h, 1)],
                        'desc': hd.get('desc'), 'conf': hd.get('conf'),
                        'file': os.path.relpath(fp, ROOT).replace('\\', '/'),
                        'size': list(hc.size)})
                    n_head += 1
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                print('p%d 格%-3s heads=%d' % (r['page'], pn.get('id'), len(heads)), flush=True)
    print('完成，新增人头 %d 张' % n_head)


if __name__ == '__main__':
    sys.exit(main())
