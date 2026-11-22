# -*- coding: utf-8 -*-
"""把 build_viewer.py 里 rep/thumb 的 <img> 换成带黑边裁剪的版本。"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = os.path.join(ROOT, 'tools', 'util', 'build_viewer.py')

s = io.open(P, encoding='utf-8').read()
o = s

a = """      ${p.rep ? '<img class="rep" src="../' + p.rep + '" loading="lazy" alt="">' : ''}"""
b = """      ${p.rep ? '<div class="repw"><img src="../' + p.rep + '" loading="lazy" alt="" ' + trimAttr(p.rep) + '></div>' : ''}"""
s = s.replace(a, b)

c = """         <img src="../${img}" loading="lazy" alt="">"""
d = """         <img src="../${img}" loading="lazy" alt="" ${trimAttr(img)}>"""
s = s.replace(c, d)

if s != o:
    io.open(P, 'w', encoding='utf-8').write(s)
    print('patched: rep=%s thumb=%s' % (b in s, d in s))
else:
    print('no change; anchors:', a[:20] in s, c[:20] in s)
