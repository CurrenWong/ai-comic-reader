# -*- coding: utf-8 -*-
"""M1 批量跑章：OCR → 视觉结构化 → 挂格 → 聚类 → 锚点 → 章摘要。

用法：
  python tools/pipeline/run_all.py --chapters 01,03,04 --workers 3
  python tools/pipeline/run_all.py --vol 1 --upto 10 --workers 3
断点续跑：ocr.jsonl 按 sha1、pages.vlm.jsonl 按 file 判重。
"""
import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))


IDX = os.path.join(ROOT, 'data', 'index.json')
OCR = os.path.join(ROOT, 'data', 'ocr.jsonl')
VLM = os.path.join(ROOT, 'data', 'pages.vlm.jsonl')
PY = sys.executable

_lock = threading.Lock()


def load_done():
    ocr_done, vlm_done = set(), set()
    if os.path.exists(OCR):
        for l in open(OCR, encoding='utf-8'):
            try:
                ocr_done.add(json.loads(l)['sha1'])
            except Exception:
                pass
    if os.path.exists(VLM):
        for l in open(VLM, encoding='utf-8'):
            try:
                vlm_done.add(json.loads(l)['file'])
            except Exception:
                pass
    return ocr_done, vlm_done


def do_ocr(jobs, workers):
    """jobs: [(entry)]"""
    import step02_ocr
    from rapidocr_onnxruntime import RapidOCR
    local = threading.local()

    def worker(e):
        if not hasattr(local, 'eng'):
            local.eng = RapidOCR()
        p = os.path.join(ROOT, e['file'])
        im_lines, size = _ocr_with(local.eng, p)
        rec = {'page': e['page'], 'file': e['file'], 'sha1': e['sha1'],
               'size': size, 'lines': im_lines, 'n': len(im_lines)}
        with _lock:
            with open(OCR, 'a', encoding='utf-8') as f:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
        return e['page'], len(im_lines)

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for i, res in enumerate(ex.map(worker, jobs), 1):
            print('   OCR %d/%d  p%d lines=%d' % (i, len(jobs), res[0], res[1]), flush=True)


def _ocr_with(eng, path):
    import numpy as np
    from PIL import Image

    im = Image.open(path).convert('RGB')
    w, h = im.size
    big = np.array(im.resize((w * 2, h * 2), Image.LANCZOS))
    res, _ = eng(big)
    lines = []
    for box, txt, conf in (res or []):
        xs = [p[0] / 2 for p in box]
        ys = [p[1] / 2 for p in box]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        lines.append({'text': txt, 'conf': round(float(conf), 3),
                      'box': [round(v, 1) for v in (x0, y0, x1, y1)],
                      'norm': [round(x0 / w * 1000), round(y0 / h * 1000),
                               round((x1 - x0) / w * 1000), round((y1 - y0) / h * 1000)]})
    lines.sort(key=lambda l: (l['box'][1], l['box'][0]))
    return lines, [w, h]


def do_vlm(jobs, workers):
    import step03_page_vlm

    def worker(e):
        p = os.path.join(ROOT, e['file'])
        try:
            data, usage = s6_page.run(p)
        except Exception as ex:
            print('   ! p%d 失败：%s' % (e['page'], str(ex)[:120]), flush=True)
            return e['page'], -1
        rec = {'file': e['file'], 'vlm': data, 'usage': usage}
        with _lock:
            with open(VLM, 'a', encoding='utf-8') as f:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
        return e['page'], len(data.get('panels') or [])

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for i, res in enumerate(ex.map(worker, jobs), 1):
            print('   VLM %d/%d  p%d panels=%d' % (i, len(jobs), res[0], res[1]), flush=True)


def run(cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='ignore')
    out = (r.stdout or '').strip().splitlines()
    return r.returncode, (out[-1] if out else ''), (r.stderr or '')[-300:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapters')
    ap.add_argument('--vol', type=int)
    ap.add_argument('--upto', type=int, default=99)
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--skip-vlm', action='store_true')
    a = ap.parse_args()

    idx = json.load(open(IDX, encoding='utf-8'))
    entries = idx['entries']
    if a.vol:
        entries = [e for e in entries if e['vol'] == a.vol]
    if a.chapters:
        want = {x.strip() for x in a.chapters.split(',')}
        entries = [e for e in entries if '%02d' % e['chapter_index'] in want]
    else:
        entries = [e for e in entries if 0 < e['chapter_index'] <= a.upto]

    ocr_done, vlm_done = load_done()
    todo_ocr = [e for e in entries if e['sha1'] not in ocr_done]
    todo_vlm = [] if a.skip_vlm else [e for e in entries if e['file'] not in vlm_done]
    print('章 %d 个 / 页 %d ｜待 OCR %d ｜待 VLM %d'
          % (len({e['chapter'] for e in entries}), len(entries), len(todo_ocr), len(todo_vlm)))

    if todo_ocr:
        print('— OCR —', flush=True)
        do_ocr(todo_ocr, a.workers)
    if todo_vlm:
        print('— VLM —', flush=True)
        do_vlm(todo_vlm, min(a.workers, 4))

    # 逐章后处理
    chapters = sorted({(e['chapter_index'], e['chapter']) for e in entries})
    for ci, ch in chapters:
        short = ch.split(' ')[-1]
        print('— 后处理 ch%02d %s —' % (ci, ch), flush=True)
        # 顺序要紧：s4 会重建 panels.jsonl，必须先挂人物/姓名，再聚类，最后汇总
        for tool, extra in [('step04_bubbles.py', None),
                            ('step14_attach_persons.py', None),
                            ('step15_attach_names.py', None),
                            ('step16_attach_char_names.py', None),
                            ('step08_chapter_clusters.py', None),
                            ('step11_anchors.py', None),
                            ('step12_apply_anchors.py', None),
                            ('step17_summary.py', None)]:
            rc, last, err = run([PY, os.path.join(ROOT, 'tools', 'pipeline', tool), '--chapter', short])
            print('   %-20s rc=%d %s %s' % (tool, rc, last[:80], err.strip()[:120]), flush=True)


if __name__ == '__main__':
    main()
