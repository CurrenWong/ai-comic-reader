import os
import json
import io

os.chdir(r'D:\Project\AI_comic_reader')
idx = {e['page']: e for e in json.load(open('data/index.json', encoding='utf-8'))['entries']}

rows = []
for line in io.open('data/panels.jsonl', encoding='utf-8'):
    r = json.loads(line)
    if r.get('coord') == '1000':
        continue
    rows.append(r)

print('可用页 %d' % len(rows))


def rate(S):
    ok = tot = 0
    for r in rows:
        e = idx.get(int(r['page']))
        if not e:
            continue
        W, H = e['size']
        panels = [(p['bbox'], W, H) for p in r['panels'] if p.get('bbox')]
        if not panels:
            continue
        bubbles = []
        for p in r['panels']:
            for b in p.get('bubbles', []):
                bubbles.append(b['box'])
        for b in r.get('orphan_bubbles', []):
            bubbles.append(b['box'])
        for x0, y0, x1, y1 in bubbles:
            cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
            tot += 1
            hit = False
            for (bx, by, bw, bh), _, _ in panels:
                px, py = bx / S, by / S
                pw, ph = bw / S, bh / S
                if px <= cx <= px + pw and py <= cy <= py + ph:
                    hit = True
                    break
            ok += 1 if hit else 0
    return ok, tot, (100.0 * ok / tot if tot else 0)


print('S      挂格/总    比例')
for i in range(8, 36):
    S = i / 10.0
    ok, tot, pct = rate(S)
    print('%.1f   %4d/%4d  %5.1f%%' % (S, ok, tot, pct))
