# -*- coding: utf-8 -*-
"""S7 章级汇总 v2

- LLM 只写「一句话 / 逐页要点 / 存疑」
- 出场人物由代码聚类生成（跨页合并同一个人），不交给模型
"""
import argparse
import difflib
import json
import os
import re
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

import vlm  # noqa: E402

PANELS = os.path.join(ROOT, 'data', 'panels.jsonl')
OUTDIR = os.path.join(ROOT, 'chapters')
SIM = 0.60

PROMPT = """你在整理一部中文漫画的逐页记录。下面是机器识别出的结构化事实（人物名已脱敏为 unknown_N，不要猜真实姓名）。

【本章】卷 %(vol)s · %(chapter)s · 共 %(npages)d 页

【事实】
%(facts)s

【只输出下面三节，不要其它内容】
## 本章一句话
（一到两句，写清谁做了什么、结果如何；不要写"本章讲述了"）

## 逐页要点
（每页一行，格式 `p<页号> —— ` 后接 1-2 句事实；台词照抄原句）

## 存疑
（识别不清 / 动作不明 / 台词断句可疑，逐条列出，标明页号；没有就写「无」）

【硬规则】
1. 只用上面给出的事实，禁止补背景、禁止解释人物关系。
2. 台词引用必须逐字照抄，不要改写或用同义词替换。
3. 人物写法：事实里给了「人物名=老君/清凝」就直接用这个名字（同一名字跨页是同一人）；该格没有名字时，用「外观」里的描述或 unknown_N。不要给任何人物编造名字。
4. 不要输出思考过程。"""


def collect(rows):
    """返回 [(page, name, appearance)]"""
    out = []
    for r in rows:
        for pn in r['panels']:
            for c in pn.get('chars') or []:
                ap = (c.get('appearance') or '').strip()
                nm = (c.get('name') or '').strip()
                if not ap and not nm:
                    continue
                out.append((r['page'], nm, ap))
    return out


def cluster(items):
    """按外观描述做贪心聚类（同一个人在不同页的描述应高度相似）。"""
    clusters = []
    for page, name, ap in items:
        key = ap or name
        best, score = None, 0.0
        for cl in clusters:
            s = difflib.SequenceMatcher(None, key, cl['rep']).ratio()
            if s > score:
                best, score = cl, s
        if best is not None and score >= SIM:
            best['pages'].add(page)
            best['n'] += 1
            if name and name.startswith(('清凝', '老君', '无限', '谛听', '玄离', '阿根', '小白')):
                best['real'] = name
        else:
            clusters.append({'rep': key, 'pages': {page}, 'n': 1,
                             'real': name if not name.startswith('unknown') else None})
    clusters.sort(key=lambda c: (-len(c['pages']), -c['n']))
    return clusters


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter', required=True)
    a = ap.parse_args()

    rows = [json.loads(l) for l in open(PANELS, encoding='utf-8')]
    rows = [r for r in rows if a.chapter in r['chapter']]
    if not rows:
        raise SystemExit('没有该章数据')

    facts = []
    for r in rows:
        for pn in r['panels']:
            seen, uniq = set(), []
            for c in pn.get('chars') or []:
                nm = c.get('name') or 'unknown'
                ap_ = (c.get('appearance') or '').strip()
                t = nm + ('(' + ap_ + ')' if ap_ else '')
                if t not in seen:
                    seen.add(t)
                    uniq.append(t)
            ids = pn.get('persons') or []
            wids = [x for x in (pn.get('persons_weak') or []) if x not in ids]
            tag = ''
            if ids:
                tag = ' [人物编号:%s]' % ','.join(ids)
            elif wids:
                tag = ' [疑%s]' % ','.join(wids)
            names = pn.get('char_names') or []
            facts.append('p%d [格%s %s]%s 人物名=%s | 外观=%s | 动作=%s | 台词=%s' % (
                r['page'], pn.get('id'), pn.get('shot') or '', tag,
                '/'.join(names) if names else '无',
                '; '.join(uniq[:4]) or '无',
                pn.get('action') or 'unknown',
                pn.get('dialogue') or ''))

    p = PROMPT % {'vol': rows[0]['vol'], 'chapter': rows[0]['chapter'],
                  'npages': len(rows), 'facts': '\n'.join(facts)}
    txt, u = vlm.ask_text(p, max_tokens=2200, temperature=0.15)

    cls = cluster(collect(rows))
    cast = ['## 出场人物（代码聚类，跨页合并）', '',
            '| 簇 | 出现页 | 次数 | 外观（模型原话） |', '|---|---|---|---|']
    for i, c in enumerate(cls[:24], 1):
        pages = sorted(c['pages'])
        tag = c['real'] or ('U%02d' % i)
        cast.append('| %s | %s | %d | %s |' % (
            tag, ('p%d–p%d' % (pages[0], pages[-1])) if len(pages) > 1 else 'p%d' % pages[0],
            c['n'], (c['rep'][:58] + ('…' if len(c['rep']) > 58 else '')).replace('|', '/')))

    os.makedirs(OUTDIR, exist_ok=True)
    slug = re.sub(r'[\\/:*?"<>|\s]+', '', rows[0]['chapter'])[:20]
    out = os.path.join(OUTDIR, 'v%d-%s.md' % (rows[0]['vol'], slug))
    with open(out, 'w', encoding='utf-8') as f:
        f.write('# %s（卷 %d，p%d–p%d）\n\n' % (rows[0]['chapter'], rows[0]['vol'],
                                              rows[0]['page'], rows[-1]['page']))
        f.write('> 自动生成：S3 OCR + S6 视觉结构化 + S7 汇总；未经人工校订。\n\n')
        f.write(txt.strip() + '\n\n')
        f.write('\n'.join(cast) + '\n')
    print('->', out)
    print('   簇 %d 个（原始条目 %d），tok %s/%s' % (len(cls), len(collect(rows)),
                                                  u['prompt'], u['completion']))


if __name__ == '__main__':
    sys.exit(main())
