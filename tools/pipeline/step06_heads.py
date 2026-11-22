# -*- coding: utf-8 -*-
"""S2c 从格子切出人头（并发版）。

单格裁图后让模型给头框：整页问会退化成整格，单格问才准（已实测）。
产物：chars/heads/*.jpg + data/heads.jsonl（按 key 幂等）
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import sys
import threading

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

import vlm  # noqa: E402

PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
OUT = os.path.join(ROOT, 'data', 'heads.jsonl')
HEADS = os.path.join(ROOT, 'chars', 'heads')
TMP = os.path.join(ROOT, 'data', 'tmp')
LOCK = threading.Lock()

PROMPT = """这是一格漫画。请给出画面中**每个可见人物的头部**外接框（含头发，**不含肩膀和身体**）。

坐标用 0-1000 归一化，相对这张图：[左, 上, 宽, 高]。

输出 JSON：
{"heads":[{"bbox":[x,y,w,h],"desc":"发型+发色+瞳色+显著配饰，用于辨认","conf":0.0}]}

规则：
1. 只框头部：下边界到下巴/颈部为止，**不要包含肩膀、胸部和手臂**。
2. 头部是竖长的：**宽应小于高**（宽 ≤ 高度的 1.2 倍）。框得太宽说明框进了身体。
3. 远景里的小人物、群像里的每个头都要框，不要因为小就跳过。
4. 不要框台词气泡、不要框整格。
5. 侧脸、背影也照框。
6. 只输出 JSON。"""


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


def work(job):
    r, pn = job
    key = '%d_%s' % (r['page'], pn.get('id'))
    im = Image.open(os.path.join(ROOT, r['file'])).convert('RGB')
    W, H = im.size
    x, y, w, h = pn['bbox']
    box = (int(x / 1000 * W), int(y / 1000 * H),
           int((x + w) / 1000 * W), int((y + h) / 1000 * H))
    if box[2] - box[0] < 40 or box[3] - box[1] < 40:
        return None
    crop = im.crop(box)
    big = crop.resize((crop.size[0] * 3, crop.size[1] * 3), Image.LANCZOS)
    os.makedirs(TMP, exist_ok=True)
    tmp = os.path.join(TMP, 'pc_%s.jpg' % key)
    big.save(tmp, quality=94)

    data, _ = ask_heads(tmp)
    heads = data.get('heads') or []
    rec = {'key': key, 'page': r['page'], 'panel': pn.get('id'),
           'chapter': r['chapter'], 'heads': []}
    for i, hd in enumerate(heads, 1):
        bb = hd.get('bbox') or []
        if len(bb) != 4 or bb[2] < 20 or bb[3] < 20:
            continue
        # 实测：模型返回的是 [x0, y0, x1, y1] 四个角点（不是 x,y,w,h）。
        # 数值 ≤1000 按归一化，>1000 按 big 像素。
        bw_, bh_ = big.size
        if max(bb) <= 1000.5:
            x0, y0 = bb[0] / 1000 * bw_, bb[1] / 1000 * bh_
            x1, y1 = bb[2] / 1000 * bw_, bb[3] / 1000 * bh_
        else:
            x0, y0, x1, y1 = bb[0], bb[1], bb[2], bb[3]
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(bw_, x1), min(bh_, y1)
        if x1 - x0 < 8 or y1 - y0 < 8:
            continue
        hc = big.crop((int(x0), int(y0), int(x1), int(y1)))
        hw, hh2 = hc.size
        ratio = max(hw, hh2) / max(1.0, min(hw, hh2))
        area = (hw * hh2) / float(bw_ * bh_)
        kind = 'head'
        if ratio > 1.35 or area > 0.40:
            kind = 'body'
        fn = 'p%04d_%s_%d.jpg' % (r['page'], pn.get('id'), i)
        fp = os.path.join(HEADS, fn)
        hc.save(fp, quality=93)
        rec['heads'].append({
            'i': i, 'bbox_in_panel': bb,
            'desc': hd.get('desc'), 'conf': hd.get('conf'), 'kind': kind,
            'file': os.path.relpath(fp, ROOT).replace('\\', '/'),
            'size': list(hc.size)})
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--pages', help='只处理这些页，逗号分隔，如 15,23,43')
    ap.add_argument('--heads-dir', help='裁图输出目录（默认 chars/heads）')
    ap.add_argument('--out', help='jsonl 输出（默认 data/heads.jsonl）')
    ap.add_argument('--dry', action='store_true', help='只统计待跑格数，不调用模型')
    a = ap.parse_args()

    global HEADS, OUT
    if a.heads_dir:
        HEADS = os.path.join(ROOT, a.heads_dir)
    if a.out:
        OUT = os.path.join(ROOT, a.out)

    os.makedirs(HEADS, exist_ok=True)
    rows = [json.loads(l) for l in open(PANELS, encoding='utf-8')]
    if a.chapter:
        rows = [r for r in rows if a.chapter in r['chapter']]
    if a.pages:
        want = {int(x) for x in a.pages.split(',') if x.strip()}
        rows = [r for r in rows if int(r['page']) in want]

    done = set()
    if os.path.exists(OUT):
        for l in open(OUT, encoding='utf-8'):
            try:
                done.add(json.loads(l)['key'])
            except Exception:
                pass

    jobs = []
    for r in rows:
        for pn in r['panels']:
            if not pn.get('bbox'):
                continue
            if '%d_%s' % (r['page'], pn.get('id')) in done:
                continue
            jobs.append((r, pn))
    if a.limit:
        jobs = jobs[:a.limit]
    print('待切格 %d（已完成 %d）' % (len(jobs), len(done)), flush=True)
    if a.dry:
        est = len(jobs) * 22.0 / max(1, a.workers) / 60
        print('预估 %.0f 分钟（按 22s/格、%d 并发）' % (est, a.workers))
        return 0

    n = 0
    with open(OUT, 'a', encoding='utf-8') as f, cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(work, j): j for j in jobs}
        for i, fut in enumerate(cf.as_completed(futs), 1):
            try:
                rec = fut.result()
            except Exception as ex_:
                print('  ! 失败 %s' % str(ex_)[:80], flush=True)
                continue
            if not rec:
                continue
            with LOCK:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                f.flush()
            n += 1
            if i % 20 == 0:
                print('  %d/%d' % (i, len(jobs)), flush=True)
    print('完成 %d 格' % n)


if __name__ == '__main__':
    sys.exit(main())
