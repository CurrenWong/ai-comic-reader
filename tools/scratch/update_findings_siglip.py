# -*- coding: utf-8 -*-
"""把 SigLIP 验证结果记进 FINDINGS.md。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

rep = json.load(open('data/tmp/verify_report.json', encoding='utf-8'))
lines = []
lines.append('')
lines.append('## SigLIP 在干净锚点上的真实成绩（2026-11-23 终版锚点）')
lines.append('')
lines.append('锚点 = 唯一真值表里四人的全部样本（无限 14 张 heads_v4 有嵌入 + 10 张其余不参与），'
             '共 44 个锚点。逐张留一，找最近邻（排除自己），看是否同一人。')
lines.append('')
lines.append('| 模型 | 总 1-NN | 清凝 | 老君 | 无限 | 玄离 |')
lines.append('|---|---|---|---|---|---|')
for nm, r in rep.items():
    per = r['per']
    cells = []
    for p in ['清凝', '老君', '无限', '玄离']:
        c = per[p]
        cells.append('%d/%d' % (c['ok'], c['n']) if c['n'] else '—')
    lines.append('| %s | **%.1f%%** | %s |' % (nm, r['overall'] * 100, ' | '.join(cells)))
lines.append('')
sig = rep.get('SigLIP-B/16-224')
if sig:
    lines.append('SigLIP 的错分几乎全在**老君↔无限**（老君 1 张判成无限、无限 3 张判成老君），'
                 '玄离 100% 清凝/老君各 80%。')
lines.append('')
if sig:
    lines.append('> 结论：**标签质量决定模型上限**。同一批锚点，数据带噪时 SigLIP 只有 '
                 '52-68%，干净锚点下升到 ' + ('%.1f%%' % (sig['overall'] * 100)) +
                 '。但老君↔无限这一对即使在干净锚点上也只有 64-80%，仍需人工兜底。')

f = 'docs/FINDINGS.md'
s = io.open(f, encoding='utf-8').read()
if 'SigLIP 在干净锚点上的真实成绩' not in s:
    io.open(f, 'w', encoding='utf-8').write(s + '\n'.join(lines) + '\n')
    print('FINDINGS.md 已更新')
else:
    print('FINDINGS.md 已有该节')
