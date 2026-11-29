# -*- coding: utf-8 -*-
"""按气泡内各 OCR 行的说话人重算气泡说话人：混合气泡标成「旁白+p1」/「多人」。

不调 API，只改 data/tmp/interp5c/text_fix/bubbles.json。
"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
P = 'data/tmp/interp5c/text_fix/bubbles.json'
BUB = json.load(io.open(P, encoding='utf-8'))
C = json.load(io.open('data/tmp/interp5c/c_layer.json', encoding='utf-8'))

for pg, bubbles in BUB.items():
    spk = {l['no']: l.get('speaker') for l in (C[str(pg)].get('lines') or [])}
    for b in bubbles:
        ss = [spk.get(n) for n in b.get('nos') or []]
        chars = [s for s in ss if s and s != 'NARRATION']
        narr = any(s == 'NARRATION' for s in ss)
        uniq = []
        for s in chars:
            if s not in uniq:
                uniq.append(s)
        if len(uniq) == 1 and not narr:
            b['speaker'] = uniq[0]
            b['speaker_note'] = ''
        elif len(uniq) == 1 and narr:
            b['speaker'] = uniq[0]
            b['speaker_note'] = '气泡内含旁白行'
        elif len(uniq) > 1:
            b['speaker'] = None
            b['speaker_note'] = '多说话人：' + '、'.join(uniq)
        elif narr:
            b['speaker'] = 'NARRATION'
            b['speaker_note'] = ''
        else:
            b['speaker'] = None
            b['speaker_note'] = '无说话人标注'
io.open(P, 'w', encoding='utf-8').write(json.dumps(BUB, ensure_ascii=False, indent=1))
mix = sum(1 for bl in BUB.values() for b in bl if b.get('speaker_note'))
multi = sum(1 for bl in BUB.values() for b in bl if b.get('speaker_note', '').startswith('多说话人'))
print('气泡 %d 条；带说明 %d 条（其中多说话人 %d）'
      % (sum(len(v) for v in BUB.values()), mix, multi))
