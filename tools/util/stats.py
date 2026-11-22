# -*- coding: utf-8 -*-
"""统计当前进度与花费。"""
import sys
import json, os, collections


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))


def load(p):
    if not os.path.exists(os.path.join(ROOT, p)):
        return []
    return [json.loads(l) for l in open(os.path.join(ROOT, p), encoding='utf-8')]

ocr = load('data/ocr.jsonl')
vlm = load('data/pages.vlm.jsonl')
pan = load('data/panels.jsonl')
anc = load('data/anchors.jsonl')
idx = json.load(open(os.path.join(ROOT, 'data/index.json'), encoding='utf-8'))

print('页总量      : %d' % idx['pages'])
print('OCR 已做    : %d 页（%.1f%%）' % (len(ocr), 100 * len(ocr) / idx['pages']))
print('VLM 已做    : %d 页（%.1f%%）' % (len(vlm), 100 * len(vlm) / idx['pages']))
print('panels 记录 : %d 页 / %d 格' % (len(pan), sum(len(r['panels']) for r in pan)))
tb = sum(len(p.get('bubbles') or []) for r in pan for p in r['panels'])
print('格内气泡    : %d（未挂格 %d）' % (tb, sum(len(r.get('orphan_bubbles') or []) for r in pan)))
print('锚点        : %d（%s）' % (len(anc), '、'.join(sorted({a['name'] for a in anc}))))
tin = sum((v.get('usage') or {}).get('prompt') or 0 for v in vlm)
tout = sum((v.get('usage') or {}).get('completion') or 0 for v in vlm)
print('VLM token   : in %.1f 万 / out %.1f 万' % (tin / 1e4, tout / 1e4))
print('OCR 文本行  : %d' % sum(r['n'] for r in ocr))
print('平均行/页   : %.1f' % (sum(r['n'] for r in ocr) / max(1, len(ocr))))

# 章级产出
chd = os.path.join(ROOT, 'chapters')
files = sorted(f for f in os.listdir(chd) if f.endswith('.md'))
print('\n章摘要 %d 份:' % len(files))
for f in files:
    p = os.path.join(chd, f)
    print('  %-22s %6.1f KB' % (f, os.path.getsize(p) / 1024))
