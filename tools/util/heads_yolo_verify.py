# -*- coding: utf-8 -*-
"""组合方案：YOLO 找候选 → 规则过滤 → VLM 网格图判别 + 写描述。

用法：
  python tools/util/heads_yolo_verify.py --pages 15-34 --workers 4
产物：
  chars/temp/heads_v4/*.jpg     通过校验的头图
  data/tmp/heads_v4.jsonl       逐格记录
"""
import argparse
import concurrent.futures as cf
import io
import json
import os
import re
import sys
import threading

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw, ImageFont

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
import vlm  # noqa: E402

MODEL = 'models/head_v20s_model.onnx'
OUTDIR = 'chars/temp/heads_v4'
REC = 'data/tmp/heads_v4.jsonl'
TMP = 'data/tmp'
SIZE = 640
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)
LOCK = threading.Lock()
SKIP_DONE = set()
SCALE = [3]

_sess = None


def sess():
    global _sess
    if _sess is None:
        _sess = ort.InferenceSession(MODEL, providers=['CPUExecutionProvider'])
    return _sess


PROMPT = """图1 是漫画的一格。图2 是从这一格中裁出的若干**人头候选**，带编号（1 开始）。

请做两件事：
1. 判断哪些候选**不是人头**（例如手、火把、道具、纯背景、台词气泡），列进 rejects。
2. 对**是人头**的候选，各写一句外观描述（发型+发色+瞳色+显著配饰），用于辨认。

输出 JSON：
{"rejects":[2,5],"heads":[{"i":1,"desc":"黑色短发，圆眼，浅色衣领"}]}

规则：同一个候选只出现一次；desc 不超过 30 字；只输出 JSON。"""


def letterbox(pil):
    w, h = pil.size
    s = min(SIZE / w, SIZE / h)
    nw, nh = int(w * s), int(h * s)
    canvas = Image.new('RGB', (SIZE, SIZE), (114, 114, 114))
    canvas.paste(pil.resize((nw, nh), Image.LANCZOS), ((SIZE - nw) // 2, (SIZE - nh) // 2))
    arr = np.array(canvas, np.float32) / 255.0
    arr = (arr - MEAN) / STD
    return arr.transpose(2, 0, 1)[None], s, (SIZE - nw) // 2, (SIZE - nh) // 2


def iou(a, b):
    x0 = max(a[0], b[0]); y0 = max(a[1], b[1])
    x1 = min(a[0] + a[2], b[0] + b[2]); y1 = min(a[1] + a[3], b[1] + b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    ua = a[2] * a[3] + b[2] * b[3] - inter
    return inter / ua if ua > 0 else 0


def detect(pil, conf=0.25):
    arr, s, px, py = letterbox(pil)
    out = sess().run(None, {'images': arr})[0][0]
    if out.shape[0] < out.shape[1]:
        out = out.T
    boxes, scores = [], []
    for row in out:
        sc = float(row[4])
        if sc < conf:
            continue
        cx, cy, w, h = [float(v) for v in row[:4]]
        boxes.append([(cx - w / 2 - px) / s, (cy - h / 2 - py) / s, w / s, h / s])
        scores.append(sc)
    order = np.argsort(scores)[::-1]
    keep = []
    for i in order:
        if all(iou(boxes[i], boxes[j]) < 0.5 for j in keep):
            keep.append(i)
    return [boxes[i] for i in keep], [scores[i] for i in keep]



def detect_tiled(big, conf, win=640, overlap=0.2):
    """把大图切 640 窗口逐个检测，坐标合回原图。"""
    W, H = big.size
    if W <= win and H <= win:
        return detect(big, conf)
    stride = int(win * (1 - overlap))
    boxes, scores = [], []
    ys = list(range(0, max(1, H - win), stride)) + [max(0, H - win)]
    xs = list(range(0, max(1, W - win), stride)) + [max(0, W - win)]
    for oy in sorted(set(ys)):
        for ox in sorted(set(xs)):
            tile = big.crop((ox, oy, min(W, ox + win), min(H, oy + win)))
            tb, ts = detect(tile, conf)
            for (x, y, w, h), sc in zip(tb, ts):
                boxes.append([x + ox, y + oy, w, h])
                scores.append(sc)
    if not boxes:
        return [], []
    import numpy as _np
    order = _np.argsort(scores)[::-1]
    keep = []
    for i in order:
        if all(iou(boxes[i], boxes[j]) < 0.45 for j in keep):
            keep.append(i)
    return [boxes[i] for i in keep], [scores[i] for i in keep]


def filter_boxes(boxes, scores, bw, bh):
    out = []
    for (x, y, w, h), sc in zip(boxes, scores):
        if w < 14 or h < 14:
            continue
        ar = max(w, h) / max(1.0, min(w, h))
        if ar > 2.2:
            continue
        if (w * h) / float(bw * bh) > 0.5:
            continue
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(bw, x + w), min(bh, y + h)
        if x1 - x0 < 12 or y1 - y0 < 12:
            continue
        out.append((int(x0), int(y0), int(x1), int(y1), sc))
    return out


def grid_image(crops):
    cols = 6
    cell = 190
    rows = (len(crops) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cell, rows * cell), (250, 250, 250))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 26)
    except Exception:
        font = ImageFont.load_default()
    for i, c in enumerate(crops, 1):
        t = c.copy()
        t.thumbnail((cell - 10, cell - 10))
        cx = ((i - 1) % cols) * cell
        cy = ((i - 1) // cols) * cell
        sheet.paste(t, (cx + 5, cy + 5))
        d.rectangle([cx, cy, cx + cell - 1, cy + cell - 1], outline=(220, 220, 220))
        d.text((cx + 6, cy + 4), str(i), fill=(220, 30, 30), font=font)
    return sheet


def work(job):
    row, pn, conf = job
    e = row['_entry']
    W, H = e['size']
    im = Image.open(os.path.join(ROOT, e['file'])).convert('RGB')
    x, y, w, h = pn['bbox']
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    big = panel.resize((panel.size[0] * SCALE[0], panel.size[1] * SCALE[0]), Image.LANCZOS)
    boxes, scores = detect(big, job[2])
    cand = filter_boxes(boxes, scores, big.size[0], big.size[1])
    key = '%d_%s' % (row['page'], pn['id'])
    if not cand:
        return {'key': key, 'page': row['page'], 'panel': pn['id'],
                'n_cand': 0, 'heads': [], 'rejected': [], 'note': 'no_candidate'}

    # 省时：只有 1 个候选且置信度高时，跳过 VLM 校验
    if len(cand) == 1 and cand[0][4] >= 0.5:
        a, b, c, d, sc = cand[0]
        crop = big.crop((a, b, c, d))
        os.makedirs(os.path.join(ROOT, OUTDIR), exist_ok=True)
        fn = '%04d_%s_1.jpg' % (row['page'], pn['id'])
        crop.save(os.path.join(ROOT, OUTDIR, fn), quality=93)
        return {'key': key, 'page': row['page'], 'panel': pn['id'],
                'n_cand': 1, 'heads': [{'i': 1, 'bbox': [a, b, c, d],
                                        'score': round(sc, 3), 'desc': '',
                                        'file': '%s/%s' % (OUTDIR, fn),
                                        'size': list(crop.size)}],
                'rejected': [], 'note': 'auto'}

    crops = [big.crop((a, b, c, d)) for a, b, c, d, _s in cand]
    gp = os.path.join(TMP, 'grid_%s.jpg' % key)
    grid_image(crops).save(gp, quality=90)
    pp = os.path.join(TMP, 'panel_%s.jpg' % key)
    big.save(pp, quality=90)

    txt, _ = vlm.ask_imgs([pp, gp], PROMPT, max_tokens=1400, temperature=0.02, json_only=True)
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
    rejects = {int(i) for i in (data.get('rejects') or []) if str(i).isdigit()}
    desc = {}
    for hd in data.get('heads') or []:
        try:
            desc[int(hd.get('i'))] = hd.get('desc') or ''
        except Exception:
            pass

    heads = []
    os.makedirs(os.path.join(ROOT, OUTDIR), exist_ok=True)
    for i, ((a, b, c, d, sc), crop) in enumerate(zip(cand, crops), 1):
        if i in rejects:
            continue
        if desc and i not in desc:
            # 模型没提到这个候选：保守丢弃
            continue
        fn = '%04d_%s_%d.jpg' % (row['page'], pn['id'], i)
        crop.save(os.path.join(ROOT, OUTDIR, fn), quality=93)
        heads.append({'i': i, 'bbox': [a, b, c, d], 'score': round(sc, 3),
                      'desc': desc.get(i, ''),
                      'file': '%s/%s' % (OUTDIR, fn), 'size': list(crop.size)})
    return {'key': key, 'page': row['page'], 'panel': pn['id'],
            'n_cand': len(cand), 'heads': heads,
            'rejected': sorted(rejects), 'raw': txt[:400]}


def main():
    global OUTDIR
    ap = argparse.ArgumentParser()
    ap.add_argument('--pages', default='15-34')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--conf', type=float, default=0.25)
    ap.add_argument('--scale', type=int, default=3)
    ap.add_argument('--append', action='store_true')
    ap.add_argument('--out', default=REC)
    ap.add_argument('--outdir', default=OUTDIR,
                    help='裁图输出目录（默认 chars/temp/heads_v4）')
    a = ap.parse_args()

    OUTDIR = a.outdir
    if ',' in a.pages:
        want = {int(x) for x in a.pages.split(',') if x.strip()}
    else:
        lo, hi = [int(x) for x in a.pages.split('-')] if '-' in a.pages else \
            (int(a.pages), int(a.pages))
        want = None
    idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}
    jobs = []
    for line in io.open('data/panels.jsonl', encoding='utf-8'):
        r = json.loads(line)
        pg = int(r['page'])
        if want is not None:
            if pg not in want:
                continue
        elif not (lo <= pg <= hi):
            continue
        if pg not in idx:
            continue
        r['_entry'] = idx[pg]
        for pn in r['panels']:
            if pn.get('bbox'):
                jobs.append((r, pn, a.conf))
    SCALE[0] = a.scale
    if os.path.exists(a.out):
        for line in io.open(a.out, encoding='utf-8'):
            try:
                SKIP_DONE.add(json.loads(line)['key'])
            except Exception:
                pass
        print('已完成跳过 %d 格' % len(SKIP_DONE))
    print('页 %s，格 %d 个，conf=%.2f，放大 %d× -> %s'
          % (a.pages, len(jobs), a.conf, a.scale, OUTDIR), flush=True)

    os.makedirs(os.path.join(ROOT, OUTDIR), exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    n = 0
    tot_cand = tot_head = 0
    mode = 'a' if a.append else 'w'
    with io.open(a.out, mode, encoding='utf-8') as f, cf.ThreadPoolExecutor(a.workers) as ex:
        for rec in ex.map(work, jobs):
            if rec['key'] in SKIP_DONE:
                continue
            with LOCK:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                f.flush()
            n += 1
            tot_cand += rec['n_cand']
            tot_head += len(rec['heads'])
            if n % 10 == 0:
                print('  %d/%d  候选 %d，通过 %d' % (n, len(jobs), tot_cand, tot_head), flush=True)
    print('完成 %d 格：候选 %d，VLM 认可 %d（剔除 %d）'
          % (n, tot_cand, tot_head, tot_cand - tot_head))


if __name__ == '__main__':
    main()
