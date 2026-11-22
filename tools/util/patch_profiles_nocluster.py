# -*- coding: utf-8 -*-
"""人物档案也支持「无簇人物」：从 rule_/named_ 命中取图与外观描述。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\build_profiles.py'
s = io.open(P, encoding='utf-8').read()

# 1) 插入命中收集函数
if 'def collect_hits' not in s:
    s = s.replace("def main():", '''def collect_hits(name):
    """无簇人物：从 rule_/named_ 取命中图、页与外观描述。"""
    imgs, pages, desc = [], [], ''
    for pat in ('data/rule_%s.json' % name, 'data/named_%s.json' % name):
        d = load(pat, None)
        if not d:
            continue
        for h in d.get('hits') or []:
            if isinstance(h, dict):
                f = h.get('file')
                if f and f not in imgs:
                    imgs.append(f)
                if not desc and h.get('desc'):
                    desc = h['desc']
        pages += d.get('pages') or []
    return imgs, sorted(set(pages)), desc


def main():''', 1)

# 2) 无簇时补图与页
s = s.replace("""        rep = clusters[0].get('rep') if clusters else None""",
              """        hit_imgs, hit_pages, hit_desc = ([], [], '')
        if not clusters:
            hit_imgs, hit_pages, hit_desc = collect_hits(name)
            pages = pages or hit_pages
        rep = clusters[0].get('rep') if clusters else (hit_imgs[0] if hit_imgs else None)""")

# 3) 无簇时补一行外观
s = s.replace("""        for c in clusters:
            lines.append('- **%s** 外观：%s（发色 %s，发型 %s）' % (""",
              """        if not clusters and hit_desc:
            lines.append('- 外观：%s' % hit_desc)
        for c in clusters:
            lines.append('- **%s** 外观：%s（发色 %s，发型 %s）' % (""")

# 4) 无簇时成员数用命中数
s = s.replace("""        lines.append('- 簇成员：%d 张头图（`%s`）' % (""",
              """        if not clusters:
            lines.append('- 命中图：%d 张（规则筛人 / 台词锚点）' % len(hit_imgs))
        lines.append('- 簇成员：%d 张头图（`%s`）' % (""")

io.open(P, 'w', encoding='utf-8').write(s)
print('build_profiles 已更新：', 'collect_hits' in s, 'hit_desc' in s)
