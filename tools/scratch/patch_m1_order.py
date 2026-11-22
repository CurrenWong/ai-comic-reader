# -*- coding: utf-8 -*-
import io
p = 'tools/m1_run.py'
s = io.open(p, encoding='utf-8').read()

old = """        for tool, extra in [('s4_bubbles.py', None), ('step08_chapter_clusters.py', None),
                            ('s5_anchor.py', None), ('s5_apply_anchors.py', None),
                            ('s7_summary.py', None)]:"""
new = """        # 顺序要紧：s4 会重建 panels.jsonl，必须先挂人物/姓名，再聚类，最后汇总
        for tool, extra in [('s4_bubbles.py', None),
                            ('s6b_attach_persons.py', None),
                            ('s6c_attach_names.py', None),
                            ('s6d_name_panels.py', None),
                            ('step08_chapter_clusters.py', None),
                            ('s5_anchor.py', None),
                            ('s5_apply_anchors.py', None),
                            ('s7_summary.py', None)]:"""
assert old in s
s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8').write(s)
print('patched m1_run order')
