# -*- coding: utf-8 -*-
import io
p = 'tools/s7_summary.py'
s = io.open(p, encoding='utf-8').read()

old = """            facts.append('p%d [格%s %s] 人物=%s | 动作=%s | 台词=%s' % (
                r['page'], pn.get('id'), pn.get('shot') or '',
                '; '.join(uniq[:5]) or '无',
                pn.get('action') or 'unknown',
                pn.get('dialogue') or ''))"""
new = """            ids = pn.get('persons') or []
            wids = [x for x in (pn.get('persons_weak') or []) if x not in ids]
            tag = ''
            if ids:
                tag = ' [人物编号:%s]' % ','.join(ids)
            elif wids:
                tag = ' [疑%s]' % ','.join(wids)
            facts.append('p%d [格%s %s]%s 人物=%s | 动作=%s | 台词=%s' % (
                r['page'], pn.get('id'), pn.get('shot') or '', tag,
                '; '.join(uniq[:5]) or '无',
                pn.get('action') or 'unknown',
                pn.get('dialogue') or ''))"""
assert old in s, 'fact template not found'
s = s.replace(old, new)

old2 = "3. 人物一律用 unknown_N 原样引用，不要起名字。"
new2 = ("3. 人物一律用原样标签引用：有「人物编号:Q01」就用 Q01（同一编号跨页是同一人），"
        "只有 unknown_N 时才用 unknown_N；不要为任何编号编造姓名。")
assert old2 in s
s = s.replace(old2, new2)

io.open(p, 'w', encoding='utf-8').write(s)
print('patched s7_summary')
