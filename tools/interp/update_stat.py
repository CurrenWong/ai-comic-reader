# -*- coding: utf-8 -*-
"""按重算后的 d_layer.json 更新 stat.json 里的 D 层与头框统计，使报告与图一致。"""
import io
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

import argparse
_ap = argparse.ArgumentParser(description='按 d_layer 更新 stat.json')
_ap.add_argument('--outdir', default='data/tmp/interp5c')
_ap.add_argument('--pages', default='48,236,718,875,957')
_A = _ap.parse_args()
OUT = _A.outdir
PAGES = [int(x) for x in _A.pages.split(',') if x.strip()]

D = json.load(io.open(os.path.join(OUT, 'd_layer.json'), encoding='utf-8'))
S = json.load(io.open(os.path.join(OUT, 'stat.json'), encoding='utf-8'))
HENS = json.load(io.open(os.path.join(OUT, 'head_ens_all.json'), encoding='utf-8'))
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
rows = [json.loads(l) for l in io.open('data/heads_v4.jsonl', encoding='utf-8') if l.strip()]

if not os.path.exists(os.path.join(OUT, 'stat.json.bak_before_recalc')):
    shutil.copy2(os.path.join(OUT, 'stat.json'), os.path.join(OUT, 'stat.json.bak_before_recalc'))

ph = phi = pd = 0
for r in rows:
    if r['page'] not in PAGES:
        continue
    for h in r.get('heads') or []:
        if h.get('dup_of'):
            pd += 1
            continue
        ph += 1
        if ident.get(h['file']) or (HENS.get(h['file']) or {}).get('char'):
            phi += 1
n = len(D)
d1 = sum(1 for m in D if m.get('char'))
d2 = sum(1 for m in D if m.get('head_match'))
d2i = sum(1 for m in D if m.get('head_truth'))
ident_n = sum(1 for m in D if m.get('identity'))
near_n = sum(1 for m in D if m.get('identity_src') == '头框擦线')
none_n = sum(1 for m in D if m.get('identity_src') == '未认出')
S.update({'D1_opt_linked': d1, 'D1_opt_rate': round(100 * d1 / n, 1),
          'D2_opt_matched': d2, 'D2_rate': round(100 * d2 / n, 1),
          'D2_opt_with_identity': d2i, 'D2_rate_identity': round(100 * d2i / n, 1),
          'C_people_final_identity': ident_n,
          'final_identity_rate': round(100 * ident_n / n, 1),
          'conflicts': sum(1 for m in D if m.get('conflict')),
          'multi_head': sum(1 for m in D if m.get('multi_head')),
          'near_miss_n': near_n, 'unidentified_n': none_n,
          'policy': 'A（身份只信头框；裁图仅参考）',
          'page_heads': ph, 'page_heads_with_identity': phi, 'page_heads_dup': pd,
          'stat_src': 'recomputed from d_layer.json after template-match fix'})
json.dump(S, io.open(os.path.join(OUT, 'stat.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('已更新 stat.json：')
for k in ('D1_opt_linked', 'D1_opt_rate', 'D2_opt_matched', 'D2_rate', 'D2_opt_with_identity',
          'D2_rate_identity', 'C_people_final_identity', 'final_identity_rate', 'near_miss_n',
          'unidentified_n', 'conflicts', 'multi_head', 'page_heads', 'page_heads_with_identity',
          'page_heads_dup'):
    print('  %-26s %s' % (k, S[k]))
