# -*- coding: utf-8 -*-
"""合成 chars/人物档案.md：把散在 5 个文件里的人物信息并成一份可读档案。

数据来源（只读）：
  data/user_names.json      人工确认的映射与备注
  data/person_graph3.json   人物簇：rep / rep_desc / hair / style / members / pages / evidence
  data/final_persons.json   已确认人物的页表与扫描命中
  data/head_names.json      台词推出的名字及依据
"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

OUT = 'chars/人物档案.md'


def load(p, default):
    if os.path.exists(p):
        return json.load(open(p, encoding='utf-8'))
    return default


def rng(pages):
    """页号压缩成区间串：10、14、19-21 → '10, 14, 19–21'。"""
    ps = sorted(set(int(x) for x in pages))
    if not ps:
        return '—'
    out, s, prev = [], ps[0], ps[0]
    for p in ps[1:]:
        if p == prev + 1:
            prev = p
            continue
        out.append(str(s) if s == prev else '%d–%d' % (s, prev))
        s = prev = p
    out.append(str(s) if s == prev else '%d–%d' % (s, prev))
    return ', '.join(out)


def collect_hits(name):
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


def main():
    names = load('data/user_names.json', {})
    graph = load('data/person_graph3.json', {'persons': []})
    final = {x['name']: x for x in load('data/final_persons.json', [])}
    head_names = load('data/head_names.json', {})

    by_pid = {p['id']: p for p in graph['persons']}

    lines = ['# 人物档案', '',
             '> 自动合成，勿手改；改 `data/user_names.json` 后重跑 '
             '`python tools/util/build_profiles.py`。',
             '> 每人的「页面」= 簇内页 ∪ 全书扫描命中。', '']

    for name in names:
        info = names[name]
        pids = info.get('pids', [])
        extra = info.get('extra_members', [])
        clusters = [by_pid[p] for p in pids if p in by_pid]

        pages = []
        for c in clusters:
            pages += c.get('pages', [])
        if name in final:
            pages += final[name].get('pages', [])

        evid = []
        for c in clusters:
            for e in c.get('evidence', []) or []:
                if isinstance(e, dict) and e.get('chapter'):
                    evid.append('%s（%s，conf %.2f）' % (
                        e['chapter'], str(e.get('basis', ''))[:40], e.get('conf', 0)))
        if name in final:
            evid += ['p%d（台词自报/他人称呼）' % p for p in final[name].get('evidence', [])]

        hit_imgs, hit_pages, hit_desc = ([], [], '')
        if not clusters:
            hit_imgs, hit_pages, hit_desc = collect_hits(name)
            pages = pages or hit_pages
        rep = clusters[0].get('rep') if clusters else (
            (hit_imgs or extra or [None])[0])
        lines.append('## %s' % name)
        lines.append('')
        if rep:
            lines.append('![%s](%s)' % (name, rep))
            lines.append('')
        if not clusters and hit_desc:
            lines.append('- 外观：%s' % hit_desc)
        for c in clusters:
            lines.append('- **%s** 外观：%s（发色 %s，发型 %s）' % (
                c['id'], c.get('rep_desc', '—'), c.get('hair', '?'), c.get('style', '?')))
        lines.append('- 出场页：**%d 页** —— %s' % (len(set(pages)), rng(pages)))
        exc = set(info.get('exclude', []))
        n_mem = sum(len([m for m in c.get('members', []) if m not in exc]) for c in clusters)
        if not clusters:
            lines.append('- 命中图：%d 张（规则筛人 / 台词锚点）' % len(hit_imgs))
        if clusters:
            lines.append('- 簇成员：%d 张头图（`%s`）' % (
                n_mem + len([e for e in extra if e not in exc]),
                '、'.join(extra) if extra else '整簇归属'))
        elif extra:
            lines.append('- 人工补录图：%d 张（`%s`）' % (
                len(extra), '、'.join(extra)))
        if evid:
            lines.append('- 身份证据：%s' % '；'.join(evid[:6]))
        if info.get('note'):
            lines.append('- 人工备注：%s' % info['note'])
        lines.append('')

        # 代表图库
        pics = []
        for c in clusters:
            pics += c.get('members', [])[:3]
        if pics:
            lines.append('代表图：')
            lines.append('')
            lines.append(' '.join('![](%s)' % p for p in pics[:6]))
            lines.append('')

    # 未命名但有戏份的
    named_pids = set()
    for v in names.values():
        named_pids |= set(v.get('pids', []))
    rest = [p for p in graph['persons'] if p['id'] not in named_pids
            and len(p.get('pages', [])) >= 6]
    rest.sort(key=lambda p: -len(p.get('pages', [])))
    if rest:
        lines.append('---')
        lines.append('')
        lines.append('## 未命名（≥6 页）')
        lines.append('')
        lines.append('| 簇 | 外观 | 页数 | 代表图 |')
        lines.append('|---|---|---|---|')
        for p in rest[:15]:
            lines.append('| %s | %s | %d | `%s` |' % (
                p['id'], str(p.get('rep_desc', ''))[:44],
                len(p.get('pages', [])), p.get('rep', '')))

    io.open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('写出 %s，%d 行' % (OUT, len(lines)))


if __name__ == '__main__':
    main()
