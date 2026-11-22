# -*- coding: utf-8 -*-
"""原型 B：让模型框「整个人」，再按几何规则取头部。

对比对象：step06 现有的一步到位（模型直接给头框）。

用法：python tools/util/proto_person_boxes.py --pages 15,19,23,43
"""
import argparse
import io
import json
import os
import re
import sys
import threading

from PIL import Image

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
import vlm  # noqa: E402

OUT = 'chars/temp/heads_pB'
REC = 'data/tmp/heads_pB.jsonl'
LOCK = threading.Lock()

PROMPT = """这是漫画的一格。请框出画面中**每一个可见人物**的整体外框（从头顶到脚底或被画面截断处）。

坐标用 0-1000 归一化，格式为四角点：[x0, y0, x1, y1]。

输出 JSON：
{"persons":[{"box":[x0,y0,x1,y1],"desc":"发型+发色+衣着+显著配饰","conf":0.0}]}

规则：
1. 只框人，不要框台词气泡、背景、道具。
2. 半个身子被画面切掉也照框（框到画面边缘）。
3. 远景小人物、群像里每个人都要框，不要漏。
4. 只输出 JSON。"""


def work(job):
    row, pn = job
    e = row['_entry']
    W, H = e['size']
    im = Image.open(os.path.join(ROOT, e['file'])).convert('RGB')
    x, y, w, h = pn['bbox']
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    scale = 2
    big = panel.resize((panel.size[0] * scale, panel.size[1] * scale), Image.LANCZOS)
    tmp = os.path.join('data', 'tmp', 'pb_%d_%s.jpg' % (row['page'], pn['id']))
    big.save(tmp, quality=93)

    txt, _ = vlm.ask_img(tmp, PROMPT, max_tokens=1200, temperature=0.02, json_only=True)
    m = re.search(r'\{.*\}', txt, re.S)
    data = {}
    if m:
        try:
            data = json.loads(m.group(0))
        except Exception:
            try:
                from json_repair import repair_json
                v = repair_json(m.group(0), return_objects=True)
                data = v if isinstance(v, dict) else {}
            except Exception:
                data = {}

    bw, bh = big.size
    heads = []
    for i, p in enumerate(data.get('persons') or [], 1):
        b = p.get('box') or []
        if len(b) != 4:
            continue
        x0, y0, x1, y1 = [v / 1000.0 for v in b]
        x0, x1 = sorted((max(0.0, x0), min(1.0, x1)))
        y0, y1 = sorted((max(0.0, y0), min(1.0, y1)))
        if x1 - x0 < 0.02 or y1 - y0 < 0.03:
            continue
        # 几何取头：人物框上部 30%，宽度取中间 60%
        pw = x1 - x0
        cx = (x0 + x1) / 2
        hx0 = max(0.0, cx - pw * 0.30)
        hx1 = min(1.0, cx + pw * 0.30)
        hy0 = y0
        hy1 = min(1.0, y0 + (y1 - y0) * 0.30)
        box = (int(hx0 * bw), int(hy0 * bh), int(hx1 * bw), int(hy1 * bh))
        if box[2] - box[0] < 12 or box[3] - box[1] < 12:
            continue
        hc = big.crop(box)
        fn = 'pb%04d_%s_%d.jpg' % (row['page'], pn['id'], i)
        hc.save(os.path.join(ROOT, OUT, fn), quality=93)
        heads.append({'i': i, 'bbox_person': b, 'desc': p.get('desc'),
                      'file': os.path.join(OUT, fn).replace('\\', '/'),
                      'size': list(hc.size)})
    return {'key': '%d_%s' % (row['page'], pn['id']), 'page': row['page'],
            'panel': pn['id'], 'heads': heads, 'raw': data.get('persons')}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pages', default='15,19,23,43')
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    import concurrent.futures as cf

    want = {int(x) for x in a.pages.split(',') if x.strip()}
    idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
    jobs = []
    for line in io.open('data/panels.jsonl', encoding='utf-8'):
        r = json.loads(line)
        if int(r['page']) not in want:
            continue
        r['_entry'] = idx[int(r['page'])]
        for pn in r['panels']:
            if pn.get('bbox'):
                jobs.append((r, pn))

    os.makedirs(OUT, exist_ok=True)
    os.makedirs('data/tmp', exist_ok=True)
    n = 0
    with io.open(REC, 'w', encoding='utf-8') as f, cf.ThreadPoolExecutor(a.workers) as ex:
        for rec in ex.map(work, jobs):
            with LOCK:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                f.flush()
            n += 1
    print('完成 %d 格 -> %s' % (n, REC))


if __name__ == '__main__':
    main()
