# -*- coding: utf-8 -*-
import io
p = 'plan.html'
s = io.open(p, encoding='utf-8').read()

old_head = '<tr><th>层</th><th>文件</th><th>给谁</th><th>为什么</th></tr>'
new_head = '<tr><th>层</th><th>文件（读者）</th><th>为什么</th></tr>'
assert old_head in s
s = s.replace(old_head, new_head)

pairs = [
    ('<td>pages.jsonl（逐页一条）</td><td>程序</td>',
     '<td>pages.jsonl<br><span class="mut">给程序</span></td>'),
    ('<td>comic.db（SQLite）</td><td>你 / 我</td>',
     '<td>comic.db<br><span class="mut">SQLite，给你和我问</span></td>'),
    ('<td>chapters/*.md</td><td>读者</td>',
     '<td>chapters/*.md<br><span class="mut">给人读</span></td>'),
    ('<td>chars/*.json + 向量库</td><td>检索</td>',
     '<td>chars/*.json + 向量库<br><span class="mut">给检索</span></td>'),
]
for a, b in pairs:
    assert a in s, a
    s = s.replace(a, b)

io.open(p, 'w', encoding='utf-8').write(s)
print('ok')
