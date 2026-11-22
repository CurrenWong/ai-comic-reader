# -*- coding: utf-8 -*-
"""让「无簇人物」可正常显示与改名：忽略 NOCLUSTER_ 伪 pid；卡片加来源标记。"""
import io

# 1) build_viewer：pid_to_name 只认真簇；无簇判定看真 pid
P = r'D:\Project\AI_comic_reader\tools\util\build_viewer.py'
s = io.open(P, encoding='utf-8').read()

s = s.replace("""    pid_to_name = {}
    for name, v in names.items():
        for p in v.get('pids', []):
            pid_to_name[p] = name""",
              """    pid_to_name = {}
    for name, v in names.items():
        for p in v.get('pids', []):
            if not p.startswith('NOCLUSTER_'):
                pid_to_name[p] = name""")

s = s.replace("""    for name, v in names.items():
        if v.get('pids'):
            continue""",
              """    for name, v in names.items():
        if [p for p in v.get('pids', []) if not p.startswith('NOCLUSTER_')]:
            continue""")

# 2) 卡片：显示来源
s = s.replace("""      ${p.style ? '<span class="pill">发型 ' + p.style + '</span>' : ''}""",
              """      ${p.style ? '<span class="pill">发型 ' + p.style + '</span>' : ''}
      ${p.source === 'nocluster' ? '<span class="pill" style="background:#fef3c7;color:#92400e">无簇·规则筛人</span>' : ''}""")

io.open(P, 'w', encoding='utf-8').write(s)
print('build_viewer 已更新：', 'NOCLUSTER_' in s, '规则筛人' in s)

# 3) apply_corrections：NOCLUSTER_ 改名 = 改名字键
Q = r'D:\Project\AI_comic_reader\tools\util\apply_corrections.py'
t = io.open(Q, encoding='utf-8').read()
if 'NOCLUSTER_ 改名' not in t:
    t = t.replace("""    # 1) 改名：先把 pid 从所有名字里摘掉，再挂到新名字
    moves = []
    for pid, new in rename.items():""",
                  """    # 1) 改名：先把 pid 从所有名字里摘掉，再挂到新名字
    moves = []
    for pid, new in rename.items():
        # 无簇人物（id = NOCLUSTER_名字）：改的是名字键本身
        if pid.startswith('NOCLUSTER_'):
            old_name = pid[len('NOCLUSTER_'):]
            new_name = (new or '').strip()
            if not new_name or new_name == old_name:
                continue
            if old_name in names:
                v = names.pop(old_name)
                tgt = names.setdefault(new_name, {'pids': [], 'extra_members': [],
                                                  'note': ''})
                tgt['extra_members'] = list(dict.fromkeys(
                    tgt.get('extra_members', []) + v.get('extra_members', [])))
                tgt['note'] = (tgt.get('note', '') + ' | ' + v.get('note', '')).strip(' |')
                moves.append('%s -> %s（无簇改键）' % (old_name, new_name))
            continue""")
    io.open(Q, 'w', encoding='utf-8').write(t)
    print('apply_corrections 已支持无簇改名')
