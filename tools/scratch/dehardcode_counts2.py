# -*- coding: utf-8 -*-
"""让"计数不硬写"这条规则自洽：去掉文档里的当前条数（改指 JSON），
并收窄 doc_link_check 的报警范围（历史日志/归档/生成物不算）。"""
import io
import os

os.chdir(r'D:\Project\AI_comic_reader')

E = [
 ('docs/REPO.md',
  '| `truth_final.json` | **唯一真值表**：清凝 83 / 老君 40 / 无限 18 / 玄离 22 / 明王 30 = **193** | 人工确认 + 脚本写入 |',
  '| `truth_final.json` | **唯一真值表**（当前 5 人：清凝/老君/无限/玄离/明王）'
  '——**条数以文件内 `total`/`note` 为准，不在文档硬写** | 人工确认 + 脚本写入 |'),
 ('AGENTS.md',
  '不要在本文件硬写死**（2026-11-25 现值为 193 条：清凝 83 / 老君 40 / 无限 18 /\n  玄离 22 / 明王 30）。改了真值表必须同步重跑渲染脚本。',
  '不要在本文件硬写死**（2026-11-25 时的角色名单为：清凝 / 老君 / 无限 / 玄离 / 明王）。\n  改了真值表必须同步重跑渲染脚本。'),
 ('tools/util/name_clues.py',
  '| 真值表（当前 5 人：清凝/老君/无限/玄离/明王，共 193 条） | `data/truth_final.json` |',
  '| 真值表（当前 5 人：清凝/老君/无限/玄离/明王；条数以文件 `total` 为准） | `data/truth_final.json` |'),
]
for p, a, b in E:
    s = io.open(p, encoding='utf-8').read()
    if a not in s:
        print('  ⚠ 未匹配（跳过）：%s' % p)
        continue
    io.open(p, 'w', encoding='utf-8').write(s.replace(a, b))
    print('  已改 %s' % p)

# 收窄检查：历史/归档/生成物不算"硬写"
p = 'tools/util/doc_link_check.py'
s = io.open(p, encoding='utf-8').read()
old = """print('\\n=== 真值表数字是否被硬写进文档 ===')
for p in MDS:
    s = io.open(p, encoding='utf-8', errors='replace').read()
    for pat in ['193 条', '清凝 83']:
        if pat in s and p not in ('./docs/CLEANUP.md', './README.md'):
            print('  %-28s 含「%s」（应指向 data/truth_final.json，勿硬写）' % (p, pat))"""
new = """print('\\n=== 真值表数字是否被硬写进文档 ===')
# 不算"硬写"的文件：历史日志、归档、生成物、清理记录
SKIP_PAT = ('docs/CLEANUP.md', './README.md', 'docs/FINDINGS.md',
            'chars/真值表.md', 'tools/scratch/', 'data/_superseded/',
            'chars/README.md')
hits = 0
for p in MDS:
    if any(k in p for k in SKIP_PAT):
        continue
    s = io.open(p, encoding='utf-8', errors='replace').read()
    for pat in ['193 条', '清凝 83', '共 193']:
        if pat in s:
            hits += 1
            print('  %-28s 含「%s」（当前口径请指向 data/truth_final.json）' % (p, pat))
print('  命中 %d 处（0 为理想）' % hits)"""
if old in s:
    io.open(p, 'w', encoding='utf-8').write(s.replace(old, new))
    print('  已收窄 doc_link_check.py 的报警范围')
else:
    print('  ⚠ doc_link_check.py 未匹配，手动检查')
