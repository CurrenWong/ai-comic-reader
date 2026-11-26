# -*- coding: utf-8 -*-
"""生成 P0-5 判定清单（人读 md + 机读 json 模板）与灌入脚本。
人只需回「P2-03 = 索灵」这类短句；机读模板给灌入脚本用。
"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/pilot5'
FIN = json.load(io.open(os.path.join(OUT, 'final.json'), encoding='utf-8'))
OTHER = '其他未知角色'

items = []
for r in FIN:
    tag = r['tag']
    for p in r['persons']:
        items.append({'id': '%s-%s' % (tag, str(p['ref']).replace('_', '')),
                      'tag': tag, 'page': r['page'], 'panel': p['panel'],
                      'ref': p['ref'], 'bbox': p['box'],
                      'now': p.get('final_name'), 'sim': p.get('final_sim'),
                      'margin': p.get('final_margin'),
                      'cands': p.get('final_cands', []),
                      'why': p.get('final_why', ''),
                      'head_file': os.path.basename(p['head_path'])})
# 给每个人物列出他说的台词
for it in items:
    sp = []
    for r in FIN:
        if r['tag'] != it['tag']:
            continue
        for ln in r['lines']:
            if ln.get('speaker_ref') == it['ref'] and ln.get('panel') == it['panel']:
                sp.append(ln.get('text', ''))
    it['says'] = sp

md = ['# P0-5 判定清单（5 页 / 79 个人物）', '',
      '> 配套印像：`data/tmp/pilot5/P0五页接触印像_v4_框上带身份.zip`（每页一张，框上有标签）',
      '> **你只需回这样一行**：', '',
      '```',
      'P0236-unknown1 = 老君        # 确认',
      'P0718-unknown4 = 索灵        # 改名',
      'P0875-unknown3 = 其他未知角色   # 确认',   # 或直接写「其他未知角色」
      '```',
      '',
      '> 不确定就跳过，我只处理你明确写了的行。', '',
      '## 逐条清单', '']
cur = None
for it in items:
    if it['tag'] != cur:
        cur = it['tag']
        md.append('### %s（p%04d）' % (cur, it['page']))
        md.append('')
    md.append('- **%s** ｜格%d ｜现判：%s(%.2f，领先第二名 %.2f)｜候选：%s'
              % (it['id'], it['panel'], it['now'], it['sim'] or 0,
                 it['margin'] or 0,
                 '，'.join('%s %.2f' % (c[0], c[1]) for c in it['cands']) or '—'))
    if it['says']:
        md.append('  - 台词：%s' % '｜'.join('「%s」' % s[:18] for s in it['says'][:2]))
    md.append('  - 头图：`%s` ｜证据：%s' % (it['head_file'], it['why'][:40]))
md += ['', '## 备注', '',
       '- `现判=其他未知角色` 的条目，若其实是某个有名字的角色，请写上名字（会进入"待建角色"清单）。',
       '- 若某人被拆成多个框、或框根本没框到人，请写「%s 框错」这类简短说明。', '']

io.open('docs/P0五页待判定清单.md', 'w', encoding='utf-8').write('\n'.join(md))
json.dump(items, io.open(os.path.join(OUT, 'judge_items.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('写出 docs/P0五页待判定清单.md（%d 条）' % len(items))
print('写出 data/tmp/pilot5/judge_items.json')

# 灌入脚本
script = '''# -*- coding: utf-8 -*-
"""把用户对 P0-5 的判定灌回 pilot5/final.json，并生成「真值表补丁」供确认。
用法：python tools/scratch/apply_pjudgements.py data/tmp/pilot5/judge_items.json 判定.json
判定.json 格式：{"条目ID": "老君", ...}   值可为 角色名 / "其他未知角色" / "框错"
"""
import io
import json
import os
import sys

os.chdir(r'D:\\Project\\AI_comic_reader')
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
    print('\\n按新名字汇总（可作为新角色候选）：')
    for n, ks in sorted(newnames.items(), key=lambda x: -len(x[1])):
        print('  %-10s %d 条：%s' % (n, len(ks), '，'.join(ks[:8])))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit('用法: python tools/scratch/apply_pjudgements.py judge_items.json 判定.json')
    main(sys.argv[1], sys.argv[2])
'''
io.open('tools/scratch/apply_pjudgements.py', 'w', encoding='utf-8').write(script)
print('写出 tools/scratch/apply_pjudgements.py')
