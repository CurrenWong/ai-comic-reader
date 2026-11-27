# -*- coding: utf-8 -*-
"""口径 A：身份只信 h（头框），p（人物框）的裁图判定降级为"参考，不作结论"。
   规则：
     1) 框内最近的头有判定            → identity = 该头判定          来源=头框
     2) 头没判定但 z ≥ 95%×门限（擦线）→ identity = 疑似<角色>       来源=头框擦线
     3) 头没判定且低于擦线            → identity = 未认出（头未过门限）
     4) 框内没有头                     → identity = 未认出（框内无头）
   裁图判定一律保留在 crop_char，仅供对照，不进结论。
   写回 d_layer.json（旧文件另存 .bak_policyB），并给出 label/label_col 供画图直接用。
"""
import io
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

import argparse
_ap = argparse.ArgumentParser(description='身份口径（A：只信头框）')
_ap.add_argument('--outdir', default='data/tmp/interp5c')
_ap.add_argument('--pages', default='48,236,718,875,957')
_A = _ap.parse_args()
OUT = _A.outdir
PAGES = [int(x) for x in _A.pages.split(',') if x.strip()]

GATE = json.load(io.open('data/tmp/id_ens.jsonl.summary.json', encoding='utf-8'))['gate']
D = json.load(io.open(os.path.join(OUT, 'd_layer.json'), encoding='utf-8'))
HENS = json.load(io.open(os.path.join(OUT, 'head_ens_all.json'), encoding='utf-8'))
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
NEAR = 0.95
if not os.path.exists(os.path.join(OUT, 'd_layer.json.bak_policyB')):
    shutil.copy2(os.path.join(OUT, 'd_layer.json'), os.path.join(OUT, 'd_layer.json.bak_policyB'))

rows_log = []
for m in D:
    hm = m.get('head_match')
    hv = m.get('head_truth')
    m.pop('near_miss', None)
    if hv:
        m['identity'] = hv
        m['identity_src'] = '头框'
        m['label'], m['label_col'] = hv + '(头框)', 'red'
        m['multi_note'] = '※多头' if m.get('multi_head') else ''
        if m['multi_note']:
            m['label'] += m['multi_note']
    else:
        r0 = HENS.get(hm) or {} if hm else {}
        best, z = r0.get('best'), r0.get('z')
        ratio = (z / GATE[best]) if (best and z is not None and GATE.get(best)) else 0
        if hm and best and ratio >= NEAR:
            m['near_miss'] = {'char': best, 'z': z, 'gate': GATE[best], 'ratio': round(ratio, 3)}
            m['identity'] = None
            m['identity_src'] = '头框擦线'
            m['label'] = '疑似%s(擦线 %.2f/%.2f)' % (best, z, GATE[best])
            m['label_col'] = 'orange'
        elif hm:
            m['identity'] = None
            m['identity_src'] = '未认出'
            m['label'] = '未认出(头未过门限%s)' % (('，最像%s %.2f' % (best, z)) if best else '')
            m['label_col'] = 'gray'
        else:
            m['identity'] = None
            m['identity_src'] = '未认出'
            m['label'] = '未认出(框内无头)'
            m['label_col'] = 'gray'
    m['crop_note'] = '参考，不作结论'
    m['conflict'] = bool(m.get('identity') and m.get('crop_char')
                         and m['identity'] != m['crop_char'])
    rows_log.append((m['page'], m.get('ref'), m['label'], m.get('crop_char'),
                     m.get('conflict'), (m.get('near_miss') or {}).get('ratio')))

json.dump(D, io.open(os.path.join(OUT, 'd_layer.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('口径 A 已应用。逐条：')
for pg, ref, lab, crop, conf, ratio in sorted(rows_log, key=lambda t: (t[0], int(str(t[1])[1:] or 0))):
    print('  p%-4d %-4s %-34s ｜ 裁图参考=%-6s ｜ 与结论不一致=%s %s'
          % (pg, ref, lab, crop or '无', conf, ('擦线比%.3f' % ratio) if ratio else ''))
n = len(D)
head = sum(1 for m in D if m['identity_src'] == '头框')
near = sum(1 for m in D if m['identity_src'] == '头框擦线')
none = sum(1 for m in D if m['identity_src'] == '未认出')
print('\n合计 %d：头框确认 %d ｜ 擦线疑似 %d ｜ 未认出 %d（旧口径含裁图顶替时为 23 确认）'
      % (n, head, near, none))
