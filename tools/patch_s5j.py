# -*- coding: utf-8 -*-
import io
p = 'tools/s5j_name_by_single.py'
s = io.open(p, encoding='utf-8').read()

s = s.replace("""            hit = None""",
"""            # 章末文字/标题不入内（"第二十六话无限完"这类会把章节名当人名）
            if re.search(r'第[一二三四五六七八九十百零〇\\d]+话', dlg) or dlg.endswith(('完', '待续')):
                continue
            hit = None""")

s = s.replace("""                found = [n for n in names if n in dlg]
                if len(found) == 1:
                    hit, src = found[0], 'vocative_single'""",
"""                found = [n for n in names if n in dlg]
                if len(found) == 1:
                    n0 = found[0]
                    # 只在"被喊"的位置才算：句首/句尾/后面跟标点
                    ok = (dlg.startswith(n0) or dlg.rstrip('！!…').endswith(n0)
                          or re.search(re.escape(n0) + r'[！!，,。？?…]', dlg))
                    if ok:
                        hit, src = n0, 'vocative_single'""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched s5j')
