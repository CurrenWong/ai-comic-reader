# -*- coding: utf-8 -*-
"""档案细节：无簇人物用补录图当代表图；没有簇时不显示「簇成员」行。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\build_profiles.py'
s = io.open(P, encoding='utf-8').read()

s = s.replace("""        rep = clusters[0].get('rep') if clusters else (hit_imgs[0] if hit_imgs else None)""",
              """        rep = clusters[0].get('rep') if clusters else (
            (hit_imgs or extra or [None])[0])""")

s = s.replace("""        lines.append('- 簇成员：%d 张头图（`%s`）' % (
            n_mem + len([e for e in extra if e not in exc]),
            '、'.join(extra) if extra else '整簇归属'))""",
              """        if clusters:
            lines.append('- 簇成员：%d 张头图（`%s`）' % (
                n_mem + len([e for e in extra if e not in exc]),
                '、'.join(extra) if extra else '整簇归属'))
        elif extra:
            lines.append('- 人工补录图：%d 张（`%s`）' % (
                len(extra), '、'.join(extra)))""")

io.open(P, 'w', encoding='utf-8').write(s)
print('ok', 'elif extra:' in s)
