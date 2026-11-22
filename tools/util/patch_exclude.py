# -*- coding: utf-8 -*-
"""让排除列表生效：核对页默认标为已剔除，人物档案不再计入。"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 1) viewer：把 user_names 里的 exclude 作为默认剔除
P = os.path.join(ROOT, 'tools', 'util', 'build_viewer.py')
s = io.open(P, encoding='utf-8').read()
o = s
s = s.replace("""        'names': {k: {'pids': v.get('pids', []),""",
              """        'names': {k: {'pids': v.get('pids', []),
                      'exclude': v.get('exclude', []),""")
s = s.replace("""function isOut(p, img) {
  return ((state.exclude[p.id] || []).indexOf(img) >= 0);
}""",
              """const PRE = {};
Object.values(DATA.names || {}).forEach(v => {
  (v.pids || []).forEach(pid => { PRE[pid] = (PRE[pid] || []).concat(v.exclude || []); });
});
function isOut(p, img) {
  return ((state.exclude[p.id] || []).indexOf(img) >= 0)
      || ((PRE[p.id] || []).indexOf(img) >= 0 && !(state.include && (state.include[p.id] || []).indexOf(img) >= 0));
}""")
if s != o:
    io.open(P, 'w', encoding='utf-8').write(s)
    print('viewer 已支持默认剔除')

# 2) profiles：扣掉被剔除的图
Q = os.path.join(ROOT, 'tools', 'util', 'build_profiles.py')
t = io.open(Q, encoding='utf-8').read()
o2 = t
t = t.replace("""        lines.append('- 簇成员：%d 张头图（`%s`）' % (
            sum(len(c.get('members', [])) for c in clusters) + len(extra),""",
              """        exc = set(info.get('exclude', []))
        n_mem = sum(len([m for m in c.get('members', []) if m not in exc]) for c in clusters)
        lines.append('- 簇成员：%d 张头图（`%s`）' % (
            n_mem + len([e for e in extra if e not in exc]),""")
if t != o2:
    io.open(Q, 'w', encoding='utf-8').write(t)
    print('profiles 已扣除剔除项')
