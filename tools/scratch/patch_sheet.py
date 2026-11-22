# -*- coding: utf-8 -*-
import io
p = 'tools/gallery_sheet.py'
s = io.open(p, encoding='utf-8').read()
s = s.replace('ps = ps[:TOP]', 'ps = ps[OFF:OFF + TOP]')
if "gallery_sheet_%d.jpg" not in s:
    s = s.replace(
        "OUT = os.path.join(ROOT, 'chars', 'gallery_sheet.jpg')",
        "OUT = os.path.join(ROOT, 'chars', 'gallery_sheet%s.jpg' % ('' if OFF == 0 else '_%d' % OFF))")
io.open(p, 'w', encoding='utf-8').write(s)
print('ok')
