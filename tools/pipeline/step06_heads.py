# -*- coding: utf-8 -*-
"""S2c 从格子切出人头 —— 正式管线版（**专用检测模型 + 规则过滤 + VLM 复核**）。

⚠️ 这是 2026-11-26 修正后的正确做法。历史教训：
   · 旧版这一步是「把格图丢给 VLM 直接要头框」，框数会放大 2~3 倍（5 页实测：
     VLM 直切 81~97 框 vs 正确 33~35 头）且混入台词气泡/整格。
   · `chars/temp/heads_v4/`（3414 张，全库唯一权威头图库）本来就不是 VLM 切的，
     而是本文件实现的这条组合管线切的（原始记录见提交 0da1d6f 的
     `tools/util/heads_yolo_verify.py`：heads_full.jsonl 4274 格 / 3387~3414 头）。

管线（照原样复刻，5 页 26 格复现 24/26 格文件名序列一致）：
  1. 格来源 = data/panels.jsonl（**不是** pages.vlm.jsonl，两套格划分不同源！）
  2. 格图 ×3 LANCZOS 放大
  3. YOLO 专用头检测（models/head_v20s_model.onnx，onnxruntime）
     letterbox 640 + 大图 640 窗口 tiled 检测 + NMS（IoU 0.5 / 0.45）
  4. 规则过滤：候选边长 ≥14、宽高比 ≤2.2、面积占比 ≤0.5、裁剪 ≥12px
  5. 单候选且 score ≥0.5 → 跳过 VLM（"单候选免校验"）；否则给 VLM 看
     【图1 整格 + 图2 候选编号网格图】→ 剔除非头 + 写外貌描述；
     VLM 没提到的候选**保守丢弃**
  6. 输出：--heads-dir（默认 chars/heads；全库权威库是 chars/temp/heads_v4）
           --out（默认 data/heads.jsonl，按 key 幂等、断点续跑）

字段（保持与旧版一致，下游 step07/09/10/13/14/16/20 依赖 desc/file/chapter）：
  {key,page,panel,chapter,
   heads:[{i,bbox_in_panel(0-1000 格内归一化),desc,conf,kind,file,size,
           score,bbox_px(×3 格图像素，供画框精确还原),src}],
   n_cand,rejected,note}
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
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

import vlm  # noqa: E402

PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
INDEX = os.path.join(ROOT, 'data', 'index.json')
OUT = os.path.join(ROOT, 'data', 'heads.jsonl')
HEADS = os.path.join(ROOT, 'chars', 'heads')
TMP = os.path.join(ROOT, 'data', 'tmp')
MODEL = os.path.join(ROOT, 'models', 'head_v20s_model.onnx')
SIZE = 640
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)
LOCK = threading.Lock()
SKIP_DONE = set()
SCALE = [3]

_sess = None


def sess():
    """惰性加载 ONNX 头检测模型（首次调用才吃内存）。"""
    global _sess
    if _sess is None:
        import onnxruntime as ort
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
    x0 = max(a[0], b[0])
    y0 = max(a[1], b[1])
    x1 = min(a[0] + a[2], b[0] + b[2])
    y1 = min(a[1] + a[3], b[1] + b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    ua = a[2] * a[3] + b[2] * b[3] - inter
    return inter / ua if ua > 0 else 0


def detect(pil, conf=0.25):
    """单窗口 YOLO 检测 → (框[x,y,w,h], 分数)。"""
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
    """大格图切 640 窗口逐个检测再合并（坐标合回大图）。"""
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
    order = np.argsort(scores)[::-1]
    keep = []
    for i in order:
        if all(iou(boxes[i], boxes[j]) < 0.45 for j in keep):
            keep.append(i)
    return [boxes[i] for i in keep], [scores[i] for i in keep]


def filter_boxes(boxes, scores, bw, bh):
    """规则过滤：太小 / 太扁 / 太大 都丢。"""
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
    """候选编号网格图（给 VLM 看的图2）。"""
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


def _ask_verify(panel_p, grid_p):
    txt, _ = vlm.ask_imgs([panel_p, grid_p], PROMPT, max_tokens=1400,
                          temperature=0.02, json_only=True)
    m = re.search(r'\{.*\}', txt, re.S)
    if not m:
        return {}, txt
    try:
        return json.loads(m.group(0)), txt
    except Exception:
        try:
            from json_repair import repair_json
            v = repair_json(m.group(0), return_objects=True)
            return (v if isinstance(v, dict) else {}), txt
        except Exception:
            return {}, txt


def work(job):
    row, pn, conf = job
    e = row['_entry']
    W, H = e['size']
    im = Image.open(os.path.join(ROOT, e['file'])).convert('RGB')
    x, y, w, h = pn['bbox']
    panel = im.crop((int(x / 1000 * W), int(y / 1000 * H),
                     int((x + w) / 1000 * W), int((y + h) / 1000 * H)))
    big = panel.resize((panel.size[0] * SCALE[0], panel.size[1] * SCALE[0]), Image.LANCZOS)
    bw, bh = big.size
    key = '%d_%s' % (row['page'], pn.get('id'))
    boxes, scores = detect_tiled(big, conf)
    cand = filter_boxes(boxes, scores, bw, bh)

    os.makedirs(os.path.join(ROOT, HEADS), exist_ok=True)
    rec = {'key': key, 'page': row['page'], 'panel': pn.get('id'),
           'chapter': row.get('chapter'), 'heads': [], 'n_cand': len(cand),
           'rejected': [], 'note': ''}
    if not cand:
        rec['note'] = 'no_candidate'
        return rec

    def mk(i, a, b, c, d, sc, desc, tag):
        crop = big.crop((a, b, c, d))
        fn = '%04d_%s_%d.jpg' % (row['page'], pn.get('id'), i)
        fp = os.path.join(ROOT, HEADS, fn)
        crop.save(fp, quality=93)
        hw, hh = crop.size
        ratio = max(hw, hh) / max(1.0, min(hw, hh))
        area = (hw * hh) / float(bw * bh)
        return {'i': i, 'score': round(sc, 3),
                # 与旧版同义：0-1000 格内归一化
                'bbox_in_panel': [round(a / bw * 1000, 1), round(b / bh * 1000, 1),
                                  round(c / bw * 1000, 1), round(d / bh * 1000, 1)],
                'bbox_px': [a, b, c, d],
                'desc': desc, 'conf': round(sc, 3),
                'kind': 'head' if (ratio <= 1.35 and area <= 0.40) else 'body',
                'src': tag,
                'file': os.path.relpath(fp, ROOT).replace('\\', '/'),
                'size': list(crop.size)}

    # 单候选且置信度高 → 跳过 VLM（原管线的省时策略）
    if len(cand) == 1 and cand[0][4] >= 0.5:
        a, b, c, d, sc = cand[0]
        rec['heads'] = [mk(1, a, b, c, d, sc, '', 'yolo_auto')]
        rec['note'] = 'auto(single)'
        return rec

    crops = [big.crop((a, b, c, d)) for a, b, c, d, _s in cand]
    gp = os.path.join(TMP, 'grid_%s.jpg' % key)
    pp = os.path.join(TMP, 'panel_%s.jpg' % key)
    os.makedirs(TMP, exist_ok=True)
    grid_image(crops).save(gp, quality=90)
    big.save(pp, quality=90)
    data, raw = _ask_verify(pp, gp)
    rejects = {int(i) for i in (data.get('rejects') or []) if str(i).isdigit()}
    desc = {}
    for hd in data.get('heads') or []:
        try:
            desc[int(hd.get('i'))] = hd.get('desc') or ''
        except Exception:
            pass
    rec['rejected'] = sorted(rejects)
    rec['note'] = 'vlm_verify' if data else 'vlm_failed'
    rec['raw'] = raw[:400]
    for i, ((a, b, c, d, sc), _c) in enumerate(zip(cand, crops), 1):
        if i in rejects:
            continue
        if desc and i not in desc:
            continue          # VLM 没提到 → 保守丢弃（原管线行为）
        rec['heads'].append(mk(i, a, b, c, d, sc, desc.get(i, ''), 'yolo+vlm'))
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter')
    ap.add_argument('--pages', help='如 15-34 或 48,236,718')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--heads-dir', help='裁图输出目录（默认 chars/heads；'
                                       '权威库是 chars/temp/heads_v4）')
    ap.add_argument('--outdir', dest='heads_dir', help='（别名）同 --heads-dir，'
                                                       '兼容历史命令 heads_yolo_verify.py')
    ap.add_argument('--out', help='jsonl 输出（默认 data/heads.jsonl）')
    ap.add_argument('--dry', action='store_true', help='只统计待跑格数，不调用模型')
    ap.add_argument('--conf', type=float, default=0.25)
    ap.add_argument('--scale', type=int, default=3)
    ap.add_argument('--model', help='ONNX 头检测模型（默认 models/head_v20s_model.onnx）')
    a = ap.parse_args()

    global HEADS, OUT, MODEL
    if a.heads_dir:
        HEADS = os.path.join(ROOT, a.heads_dir)
    if a.out:
        OUT = os.path.join(ROOT, a.out)
    if a.model:
        MODEL = os.path.join(ROOT, a.model)
    SCALE[0] = a.scale

    os.makedirs(HEADS, exist_ok=True)
    idx = {e['page']: e for e in json.load(open(INDEX, encoding='utf-8'))['entries']}
    rows = [json.loads(l) for l in io.open(PANELS, encoding='utf-8') if l.strip()]
    if a.chapter:
        rows = [r for r in rows if a.chapter in (r.get('chapter') or '')]
    want = None
    if a.pages:
        if ',' in a.pages:
            want = {int(v) for v in a.pages.split(',') if v.strip()}
        else:
            lo, hi = [int(v) for v in a.pages.split('-')] if '-' in a.pages else \
                (int(a.pages), int(a.pages))
    jobs = []
    for r in rows:
        pg = int(r['page'])
        if want is not None:
            if pg not in want:
                continue
        elif a.pages and not (lo <= pg <= hi):
            continue
        if pg not in idx:
            continue
        r['_entry'] = idx[pg]
        for pn in r.get('panels') or []:
            if not pn.get('bbox'):
                continue
            if '%d_%s' % (pg, pn.get('id')) in SKIP_DONE:
                continue
            jobs.append((r, pn, a.conf))
    done = set()
    if os.path.exists(OUT):
        for l in io.open(OUT, encoding='utf-8'):
            try:
                done.add(json.loads(l)['key'])
            except Exception:
                pass
        SKIP_DONE.update(done)
    jobs = [(r, pn, c) for r, pn, c in jobs if '%d_%s' % (r['page'], pn.get('id')) not in done]
    if a.limit:
        jobs = jobs[:a.limit]
    print('待切格 %d（已完成 %d）｜模型 %s ｜放大 %d× ｜conf %.2f → %s'
          % (len(jobs), len(done), os.path.relpath(MODEL, ROOT), a.scale, a.conf, HEADS), flush=True)
    if a.dry:
        print('预估 %.0f 分钟（4 并发、多候选格才调 VLM）' % (len(jobs) * 6.0 / 4 / 60))
        return 0

    n = tc = th = 0
    mode = 'a' if done else 'w'
    with io.open(OUT, mode, encoding='utf-8') as f, cf.ThreadPoolExecutor(a.workers) as ex:
        for rec in ex.map(work, jobs):
            with LOCK:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                f.flush()
            n += 1
            tc += rec.get('n_cand', 0)
            th += len(rec['heads'])
            if n % 10 == 0:
                print('  %d/%d  候选 %d，通过 %d' % (n, len(jobs), tc, th), flush=True)
    print('完成 %d 格：候选 %d，通过 %d（剔除 %d）' % (n, tc, th, tc - th))


if __name__ == '__main__':
    sys.exit(main())
