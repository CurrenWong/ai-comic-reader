# -*- coding: utf-8 -*-
"""把用户确认的「非五个主要角色」头图写进真值表的「未知角色」桶。

用法（默认只演算不写盘）：
  python tools/scratch/apply_unknown_verdicts.py --ids 1,3,5,7 --apply
  python tools/scratch/apply_unknown_verdicts.py --group A --apply
  python tools/scratch/apply_unknown_verdicts.py --retag 23=清凝 --ids 1,3 --apply

说明：
  · 编号 → 文件来自 data/tmp/unknown30/candidates.json（就是发出去的那张汇编图）
  · 写进 T['person']['未知角色']，source='用户确认(非五人)'
  · 写完自动重渲染 chars/真值表.md/.png 并跑 final_checkup + verify_siglip
  · 注意：加了这一桶之后，1-NN 复验会把它当成第 6 个类，历史数值不再直接可比
"""
import argparse
import io
import json
import os
import subprocess
import sys

os.chdir(r'D:\Project\AI_comic_reader')
BUCKET = '未知角色'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ids', help='确认的编号，如 1,3,5')
    ap.add_argument('--group', help='按组确认：A 或 B（大小写不敏感）')
    ap.add_argument('--retag', action='append', default=[],
                    help='改判：编号=角色，可多次，如 --retag 23=清凝')
    ap.add_argument('--apply', action='store_true', help='真写盘（默认只演算）')
    a = ap.parse_args()

    cand = json.load(io.open('data/tmp/unknown30/candidates.json', encoding='utf-8'))
    idx2 = {i + 1: c for i, c in enumerate(cand)}
    ids = set()
    if a.ids:
        ids |= {int(x) for x in a.ids.replace('，', ',').split(',') if x.strip().isdigit()}
    if a.group:
        g = a.group.strip().upper()
        ids |= {i for i, c in idx2.items() if c['src'].startswith(g)}
    if not ids:
        print('没给 --ids 或 --group；当前汇编里：')
        for i, c in list(idx2.items()):
            print('  #%-3d p%-5d %-6s %s' % (i, c['page'], c['src'],
                                            c.get('ctx') or ('现行认成 %s %.3f'
                                                             % (c.get('claim'),
                                                                c.get('score') or 0))))
        return 1
    retag = {}
    for r in a.retag:
        k, _, v = r.partition('=')
        retag[int(k)] = v.strip()

    T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
    bk = T['person'].setdefault(BUCKET, {'n': 0, 'files': [], 'entries': [], 'pages': [],
                                         'page_count': 0})
    add, ret = [], []
    for i in sorted(ids):
        c = idx2.get(i)
        if not c:
            print('  ! 编号 %d 不存在' % i)
            continue
        tgt = retag.get(i)
        if tgt:
            ret.append((i, c, tgt))
            continue
        if c['file'] in bk['files']:
            continue
        add.append((i, c))
    print('确认清单：#%s' % ', '.join(str(i) for i in sorted(ids)))
    print('  → 写入「%s」桶 %d 张 ｜ 改判 %d 张' % (BUCKET, len(add), len(ret)))
    for i, c in add:
        print('     #%-3d %s（p%d %s %s）' % (i, os.path.basename(c['file']), c['page'],
                                             c['src'], c.get('ctx') or
                                             ('现行认成 %s' % c.get('claim'))))
    for i, c, tgt in ret:
        print('     #%-3d %s → %s' % (i, os.path.basename(c['file']), tgt))
    if not a.apply:
        print('\n（演算模式，未写盘。加 --apply 才写）')
        return 0

    for i, c in add:
        desc = ('用户确认非五人；%s' % (('语境:' + c['ctx']) if c.get('ctx')
                                      else ('现行认成 %s %.3f' % (c.get('claim'),
                                                                  c.get('score') or 0))))
        bk['files'].append(c['file'])
        bk['entries'].append({'file': c['file'], 'page': c['page'], 'desc': desc,
                              'source': '用户确认(非五人,2026-11-26)'})
    for i, c, tgt in ret:
        v = T['person'].setdefault(tgt, {'n': 0, 'files': [], 'entries': [], 'pages': [],
                                         'page_count': 0})
        v['files'].append(c['file'])
        v['entries'].append({'file': c['file'], 'page': c['page'],
                             'desc': '用户改判（原汇编 #%d）' % i,
                             'source': '用户指认(2026-11-26)'})
    for k, v in T['person'].items():
        v['files'] = list(dict.fromkeys(v['files']))
        v['entries'] = [e for e in v['entries'] if e['file'] in v['files']]
        v['n'] = len(v['files'])
        v['pages'] = sorted({e.get('page') for e in v['entries'] if e.get('page') is not None})
        v['page_count'] = len(v['pages'])
    T['total'] = sum(v['n'] for v in T['person'].values())
    T['note'] = T.get('note', '') + ' ｜ 2026-11-26 新增「%s」桶（用户确认非五人 %d 张）' \
        % (BUCKET, len(add))
    json.dump(T, io.open('data/truth_final.json', 'w', encoding='utf-8'), ensure_ascii=False,
              indent=1)
    print('\n已写盘：total=%d ｜ %s' % (T['total'], {k: v['n'] for k, v in T['person'].items()}))
    for cmd in (['tools/util/render_truth_md.py'], ['tools/util/render_truth_final.py'],
                ['tools/util/final_checkup.py'], ['tools/util/verify_siglip.py']):
        r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        out = [x.strip() for x in (r.stdout or '').splitlines() if x.strip()]
        print('\n$ %s rc=%d' % (cmd[0], r.returncode))
        for x in out[-5:]:
            if 'Warning' not in x:
                print('   %s' % x)
    return 0


if __name__ == '__main__':
    sys.exit(main())
