# -*- coding: utf-8 -*-
"""有簇的人物也保留「规则/扫描命中图」卡片：只展示簇中没覆盖的那些图。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\build_viewer.py'
s = io.open(P, encoding='utf-8').read()

old = """    for name, v in names.items():
        if [p for p in v.get('pids', []) if not p.startswith('NOCLUSTER_')]:
            continue
        imgs, pages, rdesc = collect_hits(name)
        for e in v.get('extra_members', []):
            if e not in imgs:
                imgs.append(e)"""

new = """    for name, v in names.items():
        real_pids = [p for p in v.get('pids', []) if not p.startswith('NOCLUSTER_')]
        # 已被簇覆盖的图不再重复展示
        covered = set()
        for pid in real_pids:
            c = next((x for x in graph['persons'] if x['id'] == pid), None)
            if c:
                covered |= set(c.get('members', []))

        imgs, pages, rdesc = collect_hits(name)
        for e in v.get('extra_members', []):
            if e not in imgs:
                imgs.append(e)
        extra_imgs = [m for m in imgs if m not in covered]

        # 无簇：全量展示；有簇：只在「未被簇覆盖的命中图」够多时才单独出一张卡
        if real_pids and len(extra_imgs) < 5:
            continue
        if not real_pids:
            imgs = extra_imgs
        else:
            imgs = extra_imgs"""

if old not in s:
    raise SystemExit('锚点没找到')
s = s.replace(old, new)

# 卡片来源标记区分
s = s.replace("""      ${p.source === 'nocluster' ? '<span class="pill" style="background:#fef3c7;color:#92400e">无簇·规则筛人</span>' : ''}""",
              """      ${p.source === 'nocluster' ? '<span class="pill" style="background:#fef3c7;color:#92400e">' +
          (p.pids && p.pids.length ? '规则/扫描命中图' : '无簇·规则筛人') + '</span>' : ''}""")

# 无簇人物 id 需要唯一（有簇时也建卡，不能和名字键冲突）
s = s.replace("""            'id': 'NOCLUSTER_' + name,""",
              """            'id': ('NOCLUSTER_' + name) if not real_pids else ('HITS_' + name),""")
s = s.replace("""            'source': 'nocluster',""", """            'source': 'nocluster',""")

io.open(P, 'w', encoding='utf-8').write(s)
print('已更新')
