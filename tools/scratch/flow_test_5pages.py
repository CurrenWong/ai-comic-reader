# -*- coding: utf-8 -*-
"""五页完整流程测试：step04 → 06 → 06b → 07 → 08 → 09 → 11 → 12 → 13 → 14 → 15 → 16 → 17
   跑前备份全部会改的书级产物；跑完对比前后指标，出报告。
   页 48/236/718/875/957（分属 5 个章：约定/喜事/出关/聚集/天真）
"""
import io
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
PY = r'C:\Users\curre\.conda\envs\copaw\python.exe'
PAGES = [48, 236, 718, 875, 957]
CHS = ['约定', '喜事', '出关', '聚集', '天真']
BK = 'data/tmp/backup_flow'
os.makedirs(BK, exist_ok=True)
WATCH = ['data/panels.jsonl', 'data/head_names.json', 'data/person_clusters.json',
         'data/casts2.json', 'data/clusters.json', 'data/anchors.jsonl',
         'data/heads_v4.jsonl']

log = []


def run(args, tag, timeout=1800):
    t0 = time.time()
    r = subprocess.run([PY] + args, capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=timeout)
    dt = time.time() - t0
    out = [l for l in (r.stdout or '').strip().splitlines() if l.strip()]
    tail = ' | '.join(out[-2:])[:200] if out else ''
    err = (r.stderr or '').strip().splitlines()
    err = err[-1][:160] if err else ''
    log.append((tag, r.returncode, round(dt, 1), tail, err))
    print('%-34s rc=%-2d %5.1fs  %s' % (tag, r.returncode, dt, tail or err), flush=True)
    return r.returncode, r.stdout or ''


def panel_stats():
    """全库 + 这 5 页的面板字段覆盖。"""
    rows = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8') if l.strip()]
    st = {'rows': len(rows)}
    sel = [r for r in rows if r['page'] in PAGES]
    st['sel_rows'] = len(sel)
    for f in ['persons', 'char_names', 'page_persons', 'page_chars']:
        st['all_' + f] = sum(1 for r in rows if r.get(f))
        st['sel_' + f] = sum(1 for r in sel if r.get(f))
    st['all_panels'] = sum(len(r.get('panels') or []) for r in rows)
    st['sel_panels'] = sum(len(r.get('panels') or []) for r in sel)
    for f in ['persons', 'char_names', 'named']:
        st['all_pn_' + f] = sum(1 for r in rows for pn in (r.get('panels') or []) if pn.get(f))
        st['sel_pn_' + f] = sum(1 for r in sel for pn in (r.get('panels') or []) if pn.get(f))
    return st


print('=== 0. 预检 ===')
idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
ocr = {json.loads(l)['page'] for l in io.open('data/ocr.jsonl', encoding='utf-8')}
vlm = set()
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    f = json.loads(l)['file']
    for part in f.replace('\\', '/').split('/'):
        if part.startswith('p') and part[1:5].isdigit():
            vlm.add(int(part[1:5]))
for p in PAGES:
    e = idx[p]
    print('  p%-5d %-12s OCR %s ｜ 页VLM %s ｜ 页图 %s'
          % (p, e['chapter'], '✓' if p in ocr else '✗', '✓' if p in vlm else '✗',
             '✓' if os.path.exists(e['file']) else '✗'))
before = panel_stats()
print('  基线：panels %d 行 / %d 面板 ｜ persons %d ｜ char_names %d ｜ named %d'
      % (before['rows'], before['all_panels'], before['all_pn_persons'],
         before['all_pn_char_names'], before['all_pn_named']))

print('\n=== 1. 备份会改的书级产物 → %s ===' % BK)
for f in WATCH:
    if os.path.exists(f):
        shutil.copyfile(f, os.path.join(BK, os.path.basename(f)))
        print('  ✓ %s' % f)
for c in CHS:
    for f in os.listdir('chapters'):
        if f.endswith('.md') and c in f:
            shutil.copyfile(os.path.join('chapters', f), os.path.join(BK, f))

print('\n=== 2. 跑流程 ===')
for c in CHS:
    run(['tools/pipeline/step04_bubbles.py', '--chapter', c], 'step04 气泡/格  [%s]' % c)
run(['tools/pipeline/step06_heads.py', '--pages', ','.join(map(str, PAGES)), '--workers', '4',
     '--heads-dir', 'chars/temp/flow_test_heads', '--out', 'data/tmp/flow_test_heads.jsonl'],
    'step06 切头（YOLO 专用模型）')
run(['tools/pipeline/step06b_head_identity.py', '--heads', 'data/tmp/flow_test_heads.jsonl',
     '--emb', 'data/tmp/flow_emb', '--out', 'data/tmp/flow_identity.jsonl'],
    'step06b 判身份（SigLIP top3）')
run(['tools/pipeline/step07_head_clusters.py'], 'step07 全库头聚类')
for c in CHS:
    run(['tools/pipeline/step08_chapter_clusters.py', '--chapter', c], 'step08 章内聚类 [%s]' % c)
run(['tools/pipeline/step09_cast.py'], 'step09 章节人物表')
for c in CHS:
    run(['tools/pipeline/step11_anchors.py', '--chapter', c], 'step11 姓名锚点 [%s]' % c)
for c in CHS:
    run(['tools/pipeline/step12_apply_anchors.py', '--chapter', c], 'step12 锚点回灌 [%s]' % c)
run(['tools/pipeline/step13_name_by_single.py'], 'step13 单头格+喊名')
run(['tools/pipeline/step14_attach_persons.py'], 'step14 人物接回格')
run(['tools/pipeline/step15_attach_names.py'], 'step15 姓名挂格')
run(['tools/pipeline/step16_attach_char_names.py'], 'step16 姓名灌进格')
for c in CHS:
    run(['tools/pipeline/step17_summary.py', '--chapter', c], 'step17 章摘要 [%s]' % c)

print('\n=== 3. 跑完对比 ===')
after = panel_stats()
keys = ['rows', 'all_panels', 'all_pn_persons', 'all_pn_char_names', 'all_pn_named',
        'sel_rows', 'sel_panels', 'sel_pn_persons', 'sel_pn_char_names', 'sel_pn_named']
print('%-22s %10s %10s %8s' % ('指标', '跑前', '跑后', 'Δ'))
for k in keys:
    print('%-22s %10s %10s %+8d' % (k, before[k], after[k], after[k] - before[k]))
print('\n滚回保护检查：panels 行数 %s' % ('未丢失 ✓' if after['rows'] >= before['rows']
                                    else '⚠️ 丢了 %d 行' % (before['rows'] - after['rows'])))
bad = [t for t, rc, dt, tail, err in log if rc != 0]
print('失败步骤：%s' % (bad or '无 ✓'))

rep = ['# 五页完整流程测试（2026-11-26）', '',
       '页：%s（章：%s）' % (PAGES, '、'.join(CHS)), '',
       '| 步骤 | rc | 耗时 s | 末尾输出 |', '|---|---|---|---|']
for t, rc, dt, tail, err in log:
    rep.append('| %s | %d | %.1f | %s |' % (t, rc, dt, (tail or err).replace('|', '/')[:110]))
rep += ['', '| 指标 | 跑前 | 跑后 | Δ |', '|---|---|---|---|']
for k in keys:
    rep.append('| %s | %d | %d | %+d |' % (k, before[k], after[k], after[k] - before[k]))
io.open('docs/五页完整流程测试.md', 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
json.dump({'before': before, 'after': after, 'log': log},
          io.open('data/tmp/flow_test_report.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n报告 -> docs/五页完整流程测试.md')
