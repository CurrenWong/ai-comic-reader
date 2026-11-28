# -*- coding: utf-8 -*-
"""台词精校的对齐层：OCR **气泡**序列 ↔ VLM 抄录条目序列，做单调全局对齐（Needleman-Wunsch）。

为什么不在行级对齐：OCR 把一个气泡切成多行碎片，VLM 又把碎片并回整句，
行级会错位；气泡级 + 单调约束最稳。
为什么不用字符级：短中文片段字符高度重叠，字符级会把整页塌成一组。

输出 data/tmp/interp5c/text_fix/merged.json
  {页: {"bubbles": [{"panel":"格1","nos":[..],"ocr":"..","fix":"..","same":bool}],
        "extra": [...]}}
"""
import difflib
import io
import json
import os

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
OUT = 'data/tmp/interp5c/text_fix/merged.json'
PAGES = [48, 236, 718, 875, 957]

idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
ocr = {}
for l in io.open('data/ocr.jsonl', encoding='utf-8'):
    if l.strip():
        r = json.loads(l)
        ocr[r['page']] = r
vlm_pages = {}
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    vlm_pages[r['file']] = r.get('vlm') or {}
C = json.load(io.open('data/tmp/interp5c/c_layer.json', encoding='utf-8'))


def norm_box(b):
    a, b2, c, d = [float(v) for v in b]
    return (a, b2, c, d) if (c > a and d > b2 and a < 600) else (a, b2, a + c, b2 + d)


def build_bubbles(pg):
    """用 B 层同样的几何规则重建气泡（panel 归属 + 行距聚类）。"""
    rec = ocr.get(pg) or {}
    lines = []
    for i, ln in enumerate(rec.get('lines') or []):
        t = (ln.get('text') or '').strip()
        if not t:
            continue
        x0, y0, x1, y1 = norm_box(ln.get('norm') or ln.get('box') or [0, 0, 0, 0])
        lines.append({'no': i, 'text': t, 'box': [x0, y0, x1, y1],
                      'cy': (y0 + y1) / 2, 'h': max(1.0, y1 - y0)})
    out = []
    for p in (vlm_pages.get(idx[pg]['file']) or {}).get('panels') or []:
        bb = p.get('bbox') or p.get('box')
        if not bb:
            continue
        x, y, w, h = [float(v) for v in bb]
        inside = [l for l in lines
                  if x <= (l['box'][0] + l['box'][2]) / 2 <= x + w and y <= l['cy'] <= y + h]
        inside.sort(key=lambda l: l['cy'])
        bubbles, cur = [], []
        for l in inside:
            if cur and l['cy'] - cur[-1]['cy'] > 1.2 * max(l['h'], cur[-1]['h']):
                bubbles.append(cur)
                cur = []
            cur.append(l)
        if cur:
            bubbles.append(cur)
        for b in bubbles:
            out.append({'panel': '格' + str(p.get('id')),
                        'nos': [z['no'] for z in b],
                        'ocr': ''.join(z['text'] for z in b)})
    return out


def nw(a, b, gap=0.45):
    """Needleman-Wunsch：相似度=1-ratio 的补集；gap 罚分。"""
    n, m = len(a), len(b)
    sc = [[0.0] * (m + 1) for _ in range(n + 1)]
    bt = [[None] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        sc[i][0] = sc[i - 1][0] - gap
        bt[i][0] = 'U'
    for j in range(1, m + 1):
        sc[0][j] = sc[0][j - 1] - gap
        bt[0][j] = 'L'
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            sim = difflib.SequenceMatcher(None, a[i - 1]['ocr'], b[j - 1]['text']).ratio()
            diag = sc[i - 1][j - 1] + sim
            up = sc[i - 1][j] - gap
            lf = sc[i][j - 1] - gap
            best = max(diag, up, lf)
            sc[i][j] = best
            bt[i][j] = 'D' if best == diag else ('U' if best == up else 'L')
    pairs, i, j = [], n, m
    while i > 0 or j > 0:
        t = bt[i][j]
        if t == 'D':
            pairs.append((i - 1, j - 1))
            i, j = i - 1, j - 1
        elif t == 'U':
            pairs.append((i - 1, None))
            i -= 1
        else:
            pairs.append((None, j - 1))
            j -= 1
    pairs.reverse()
    return pairs


merged_all = {}
for pg in PAGES:
    p = 'data/tmp/interp5c/text_fix/p%04d.json' % pg
    if not os.path.exists(p):
        continue
    d = json.load(io.open(p, encoding='utf-8'))
    vitems = [{'text': v} for _, v in sorted(d['lines'].items(), key=lambda kv: int(kv[0]))]
    bubbles = build_bubbles(pg)
    pairs = nw(bubbles, vitems)
    # 说话人：C 层按 OCR 行号给，取气泡内第一个有说话人的行
    spk = {l['no']: l.get('speaker') for l in (C[str(pg)].get('lines') or [])}
    rows = []
    nfix = nsame = 0
    for bi, vi in pairs:
        b = bubbles[bi] if bi is not None else None
        v = vitems[vi] if vi is not None else None
        if b is not None and v is not None:
            sim = difflib.SequenceMatcher(None, b['ocr'], v['text']).ratio()
            b['fix'] = v['text']
            b['sim'] = round(sim, 2)
            b['same'] = (b['ocr'] == v['text'])
            if not b['same']:
                nfix += 1
            else:
                nsame += 1
            rows.append(b)
        elif b is not None:
            b['fix'] = ''
            b['sim'] = 0.0
            b['same'] = False
            rows.append(b)
        else:
            rows.append({'panel': '（VLM 补录）', 'nos': [], 'ocr': '', 'fix': v['text'],
                         'sim': 0.0, 'same': False, 'speaker': None, 'nos_spk': {}})
            nfix += 1
        if b is not None:
            ss = [spk.get(n) for n in b['nos'] if spk.get(n) and spk.get(n) != 'NARRATION']
            b['speaker'] = ss[0] if ss else ('NARRATION' if any(
                spk.get(n) == 'NARRATION' for n in b['nos']) else None)
            b['nos_spk'] = {n: spk.get(n) for n in b['nos']}
    merged_all[str(pg)] = {'bubbles': rows, 'extra': d.get('extra') or []}
    print('\n=== p%d ===  气泡 %d ｜ 对齐 %d ｜ 修正 %d ｜ 无变化 %d ｜ VLM 补录 %d'
          % (pg, len(bubbles), len(bubbles) - sum(1 for r in rows if r['panel'] == '（VLM 补录）'),
               nfix, nsame, len(d.get('extra') or [])))
    for b in rows[:16]:
        print('  %-10s [%-4s] sim=%-4s OCR: %-20s → %s'
              % (b['panel'], b.get('speaker') or '—', b.get('sim'),
                 (b['ocr'] or '')[:20], b['fix'] or '（无）'))

io.open(OUT, 'w', encoding='utf-8').write(json.dumps(merged_all, ensure_ascii=False, indent=1))
print('\n输出 %s' % OUT)
