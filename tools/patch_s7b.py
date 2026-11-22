# -*- coding: utf-8 -*-
import io
p = 'tools/s7_summary.py'
s = io.open(p, encoding='utf-8').read()

old = """            facts.append('p%d [格%s %s]%s 人物=%s | 动作=%s | 台词=%s' % (
                r['page'], pn.get('id'), pn.get('shot') or '', tag,
                '; '.join(uniq[:5]) or '无',
                pn.get('action') or 'unknown',
                pn.get('dialogue') or ''))"""
new = """            names = pn.get('char_names') or []
            facts.append('p%d [格%s %s]%s 人物名=%s | 外观=%s | 动作=%s | 台词=%s' % (
                r['page'], pn.get('id'), pn.get('shot') or '', tag,
                '/'.join(names) if names else '无',
                '; '.join(uniq[:4]) or '无',
                pn.get('action') or 'unknown',
                pn.get('dialogue') or ''))"""
assert old in s
s = s.replace(old, new)

old2 = "3. 人物一律用原样标签引用：有「人物编号:Q01」就用 Q01（同一编号跨页是同一人），只有 unknown_N 时才用 unknown_N；不要为任何编号编造姓名。"
new2 = ("3. 人物写法：事实里给了「人物名=老君/清凝」就直接用这个名字（同一名字跨页是同一人）；"
        "该格没有名字时，用「外观」里的描述或 unknown_N。不要给任何人物编造名字。")
assert old2 in s
s = s.replace(old2, new2)

io.open(p, 'w', encoding='utf-8').write(s)
print('patched s7 for char_names')
