# -*- coding: utf-8 -*-
"""把用户对 P0-5 的判定灌回 pilot5/final.json，并生成「真值表补丁」供确认。
用法：python tools/scratch/apply_pjudgements.py data/tmp/pilot5/judge_items.json 判定.json
判定.json 格式：{"条目ID": "老君", ...}   值可为 角色名 / "其他未知角色" / "框错"
"""
import io
import json
import os
import sys

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/pilot5'


def main(items_path, verdict_path):
    items = json.load(io.open(items_path, encoding='utf-8'))
    verdict = json.load(io.open(verdict_path, encoding='utf-8'))
    FIN = json.load(io.open(os.path.join(OUT, 'final.json'), encoding='utf-8'))
    byid = {it['id']: it for it in items}
    applied, newnames = [], {}
    for k, v in verdict.items():
        it = byid.get(k)
        if not it:
            print('跳过未知ID：%s' % k)
            continue
        applied.append((k, it['now'], v))
        for r in FIN:
            if r['tag'] != it['tag']:
                continue
            for p in r['persons']:
                if p['panel'] == it['panel'] and p['ref'] == it['ref']:
                    p['final_name'] = v
                    p['user_verified'] = True
            for ln in r['lines']:
                if ln.get('panel') == it['panel'] and ln.get('speaker_ref') == it['ref']:
                    ln['speaker_final'] = v
        if v not in ('其他未知角色', '框错'):
            newnames.setdefault(v, []).append(k)
    json.dump(FIN, io.open(os.path.join(OUT, 'final.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('已灌入 %d 条判定' % len(applied))
    for k, old, new in applied:
        print('  %-26s %s → %s' % (k, old, new))
    print('\n按新名字汇总（可作为新角色候选）：')
    for n, ks in sorted(newnames.items(), key=lambda x: -len(x[1])):
        print('  %-10s %d 条：%s' % (n, len(ks), '，'.join(ks[:8])))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit('用法: python tools/scratch/apply_pjudgements.py judge_items.json 判定.json')
    main(sys.argv[1], sys.argv[2])
