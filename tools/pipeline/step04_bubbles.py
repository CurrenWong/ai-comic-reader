# -*- coding: utf-8 -*-
"""S4 文本行 → 气泡聚类，挂到 S6 的 panel 上，并做名字校验。

输入：data/ocr.jsonl、data/pages.vlm.jsonl
输出：data/panels.jsonl（一行一页）

聚类规则：两行若水平重叠且垂直间距 < 1.2 倍行高，则并入同一气泡。
名字校验：模型给的人名若与人物卡发色锚点冲突，降级为 unknown_x 并保留 name_hint。
"""
import argparse
import json

import coords
import os
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

OCR = os.path.join(ROOT, 'data', 'ocr.jsonl')
VLM = os.path.join(ROOT, 'data', 'pages.vlm.jsonl')
OUT = os.path.join(ROOT, 'data', 'panels.jsonl')

NOISE = ('!', '?', '。', '…')


def load_jsonl(p):
    if not os.path.exists(p):
        return []
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]


def same_bubble(a, b):
    ax0, ay0, ax1, ay1 = a['box']
    bx0, by0, bx1, by1 = b['box']
    h = min(ay1 - ay0, by1 - by0)
    if h <= 0:
        return False
    ox = min(ax1, bx1) - max(ax0, bx0)
    if ox <= 0:
        return False
    gap = max(by0 - ay1, ay0 - by1)
    return gap < 1.2 * h


def cluster(lines):
    bubbles = []
    for ln in sorted(lines, key=lambda l: (l['box'][1], l['box'][0])):
        target = None
        for b in bubbles:
            if same_bubble(b[-1], ln):
                target = b
                break
        if target is None:
            bubbles.append([ln])
        else:
            target.append(ln)
    out = []
    for b in bubbles:
        b.sort(key=lambda l: (l['box'][1], l['box'][0]))
        text = ''.join(l['text'] for l in b)
        x0 = min(l['box'][0] for l in b)
        y0 = min(l['box'][1] for l in b)
        x1 = max(l['box'][2] for l in b)
        y1 = max(l['box'][3] for l in b)
        kind = 'speech'
        if len(b) == 1 and len(text) <= 4 and text.endswith(NOISE):
            kind = 'sfx'
        if text.endswith('。') and len(b) >= 3:
            kind = 'narration'
        out.append({'text': text, 'kind': kind,
                    'box': [x0, y0, x1, y1],
                    'conf': round(sum(l['conf'] for l in b) / len(b), 3)})
    return out


def center(box):
    return (box[0] + (box[2] - box[0]) / 2, box[1] + (box[3] - box[1]) / 2)


def in_panel(nbox, pbbox):
    # 气泡框是 [x0, y0, x1, y1]
    cx, cy = (nbox[0] + nbox[2]) / 2.0, (nbox[1] + nbox[3]) / 2.0
    px, py, pw, ph = pbbox
    return px <= cx <= px + pw and py <= cy <= py + ph


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter')
    a = ap.parse_args()

    ocr = {r['page']: r for r in load_jsonl(OCR)}
    vlm = {r['file']: r for r in load_jsonl(VLM)}
    idx = json.load(open(os.path.join(ROOT, 'data', 'index.json'), encoding='utf-8'))

    rows = []
    for e in idx['entries']:
        if a.chapter and a.chapter not in e['chapter']:
            continue
        o = ocr.get(e['page'])
        v = vlm.get(e['file'])
        if not o and not v:
            continue
        W, H = e['size']
        bubbles = cluster(o['lines']) if o else []
        for b in bubbles:                      # OCR 是页面 1× 像素 → 0-1000
            if b.get('box'):
                bx, by = W / 1000.0, H / 1000.0
                x0, y0, x1, y1 = b['box']
                b['box'] = [round(x0 / bx, 1), round(y0 / by, 1),
                            round(x1 / bx, 1), round(y1 / by, 1)]
        panels = []
        if v and 'vlm' in v:
            panels = v['vlm'].get('panels') or []
            for pn in panels:                  # 模型给的是页面 ×3 像素 → 0-1000
                if pn.get('bbox'):
                    pn['bbox'] = coords.px_to_1000(pn['bbox'], W, H, 3.0)
        for b in bubbles:
            b['panel'] = None
            for pn in panels:
                if pn.get('bbox') and in_panel(b['box'], pn['bbox']):
                    b['panel'] = pn.get('id')
                    break
        for pn in panels:
            pn['bubbles'] = [b for b in bubbles if b['panel'] == pn.get('id')]
            pn['dialogue'] = ''.join(b['text'] for b in pn['bubbles'])
        rows.append({'page': e['page'], 'chapter': e['chapter'], 'vol': e['vol'],
                     'local_page': e['local_page'], 'file': e['file'],
                     'panels': panels,
                     'orphan_bubbles': [b for b in bubbles if b['panel'] is None],
                     'page_summary': (v or {}).get('vlm', {}).get('page_summary')})

    # —— 名字校验：需要整章台词做语境，故在全部格构建完之后统一过一遍 ——
    rej_total = 0
    try:
        import step05_name_guard as ng
        roster = ng.load_roster()
        by_ch = {}
        for r in rows:
            by_ch.setdefault(r['chapter'], []).append(r)
        for ch, rs in by_ch.items():
            ctext = ng.collect_chapter_text(rs)
            for r in rs:
                for pn in r['panels']:
                    for nm, why in ng.guard(pn, roster, ctext):
                        rej_total += 1
                        if a.chapter:
                            print('  ! p%d 格%s 弃用「%s」：%s'
                                  % (r['page'], pn.get('id'), nm, why))
    except Exception as ex:
        print('  名字校验跳过：', ex)

    # 合并写：按 page 覆盖，保留其它章节
    old = {}
    if os.path.exists(OUT):
        for line in open(OUT, encoding='utf-8'):
            try:
                r0 = json.loads(line)
                old[r0['page']] = r0
            except Exception:
                pass
    for r in rows:
        old[r['page']] = r
    with open(OUT, 'w', encoding='utf-8') as f:
        for k in sorted(old):
            f.write(json.dumps(old[k], ensure_ascii=False) + '\n')

    tot_panels = sum(len(r['panels']) for r in rows)
    tot_b = sum(len(pn['bubbles']) for r in rows for pn in r['panels'])
    orph = sum(len(r['orphan_bubbles']) for r in rows)
    print('pages %d | panels %d | 格内气泡 %d | 未挂格 %d | 弃名 %d'
          % (len(rows), tot_panels, tot_b, orph, rej_total))
    print('->', OUT)


if __name__ == '__main__':
    sys.exit(main())
