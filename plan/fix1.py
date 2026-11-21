# -*- coding: utf-8 -*-
import io
p = 'plan.html'
s = io.open(p, encoding='utf-8').read()
i = s.find('</table>\n    <li><b>用哪家视觉模型')
j = s.find('</ul>', i)
print('cut', i, j)
tail = '\n  <p class="mut">这四条定完，我就能开工。前两条不定，M1 跑出来的东西没法复用。</p>\n'
s = s[:i] + '</table>' + tail + s[j + 5:]
io.open(p, 'w', encoding='utf-8').write(s)
print('ok')
