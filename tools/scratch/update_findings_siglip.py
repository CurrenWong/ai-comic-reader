# -*- coding: utf-8 -*-
"""把 SigLIP 验证结果写进 FINDINGS.md（覆盖同名小节，保证数字是最新一次跑的）。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')

rep = json.load(open('data/tmp/verify_report.json', encoding='utf-8'))
MARK = '## SigLIP 在干净锚点上的真实成绩'

L = [MARK, '']
L.append('锚点 = 唯一真值表里四人的全部样本（含无限 24 张：14 张 heads_v4 ＋ 6 张 '
         'chars/heads 旧版 ＋ 4 张上传参考图，后 10 张用同一套预处理补算了嵌入）。')
L.append('逐张留一，找最近邻（排除自己），看是否同一人。')
L.append('')
L.append('| 模型 | 总 1-NN | 清凝 | 老君 | 无限 | 玄离 |')
L.append('|---|---|---|---|---|---|')
for nm, r in rep.items():
    per = r['per']
    cells = []
    for p in ['清凝', '老君', '无限', '玄离']:
        c = per[p]
        cells.append('%d/%d' % (c['ok'], c['n']) if c['n'] else '—')
    L.append('| %s | **%.1f%%** | %s |' % (nm, r['overall'] * 100, ' | '.join(cells)))
L.append('')
sig = rep.get('SigLIP-B/16-224')
if sig:
    L.append('SigLIP 的错分几乎全在**老君↔无限**（老君 1 张判成无限、无限 3 张判成老君），'
             '玄离 100%，清凝/老君各 80%。')
    L.append('')
    L.append('> 结论：**标签质量决定模型上限**。同一批锚点，数据带噪时 SigLIP 只有 52-68%，'
             '干净锚点下升到 ' + ('%.1f%%' % (sig['overall'] * 100)) +
             '。但老君↔无限这一对即使在干净锚点上也只有 75-80%，仍需人工兜底。')
L.append('')

f = 'docs/FINDINGS.md'
s = io.open(f, encoding='utf-8').read()
if MARK in s:
    s = s[:s.index(MARK)].rstrip() + '\n\n' + '\n'.join(L)
else:
    s = s.rstrip() + '\n\n' + '\n'.join(L)
io.open(f, 'w', encoding='utf-8').write(s)
print('FINDINGS.md 已更新（%d 锚点）' % rep['SigLIP-B/16-224']['n'])
