# -*- coding: utf-8 -*-
"""用「剧情文本里的名字共现」给簇找候选身份。

方法：一个簇的成员分布在一些页上；统计这些页里出现的名字，
用 lift = P(名字 | 簇的页) / P(名字 | 全库页) 衡量富集度。
先用已确认簇（1294清凝/1346老君/1153玄离/1108老君）验证能不能复现。
产物：chars/头图聚类/簇名字线索.md
"""
import io
import json
import os
from collections import Counter, defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
NAMES = ['清凝', '老君', '无限', '玄离', '罗小白', '阿根', '小黑', '狗哥', '郑先生',
         '柱子叔', '罗小黑', '师父']
FRONT = set(range(1, 14))

pan = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8') if l.strip()]
ocr = [json.loads(l) for l in io.open('data/ocr.jsonl', encoding='utf-8') if l.strip()]
text = defaultdict(str)
for r in pan:
    text[r.get('page')] += ' ' + str(r.get('page_summary') or '')
for r in ocr:
    for x in (r.get('lines') or []):
        text[r.get('page')] += ' ' + str(x.get('text') or '')
pages = [p for p in text if p not in FRONT]
page_names = {p: {n for n in NAMES if n in text[p]} for p in pages}
base = {n: sum(1 for p in pages if n in page_names[p]) / len(pages) for n in NAMES}
print('全库页数 %d（已剔除前13页）' % len(pages))
print('名字基础出现率：%s'
      % {n: '%.1f%%' % (v * 100) for n, v in base.items() if v > 0})

# 簇成员（用完整的未确认簇表，含已确认的，便于验证）
unk = json.load(io.open('data/clusters/unknown_clusters.json', encoding='utf-8'))
mem = {c['cluster']: sorted(c['files']) for c in unk}


def pages_of_cluster(cid):
    return sorted({int(os.path.basename(f)[:4]) for f in mem[cid]}
                  - FRONT)


def lift_of(cid):
    ps = pages_of_cluster(cid)
    n = len(ps)
    if not n:
        return {}
    out = {}
    for name in NAMES:
        if base[name] == 0:
            continue
        k = sum(1 for p in ps if name in page_names[p])
        out[name] = (k, k / n / base[name])
    return {k: v for k, v in out.items() if v[0] > 0}


print('\n=== 验证：已确认簇能否被"名字富集"复现 ===')
CONF = {1294: '清凝', 1346: '老君', 1153: '玄离', 1108: '老君'}
for cid, truth in CONF.items():
    L = lift_of(cid)
    top = sorted(L.items(), key=lambda kv: -kv[1][1])[:5]
    print('  簇%-5d（真=%s，%d 页）→ %s'
          % (cid, truth, len(pages_of_cluster(cid)),
             '、'.join('%s %d页×%.1f' % (k, v[0], v[1]) for k, v in top)))

unk_list = [c for c in unk if c['cluster'] not in CONF]
unk_list.sort(key=lambda c: -c['n'])
print('\n=== 未确认大簇的名字线索 ===')
rows = []
for c in unk_list:
    cid = c['cluster']
    L = lift_of(cid)
    top = sorted(L.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:4]
    rows.append((cid, len(mem[cid]), len(pages_of_cluster(cid)), top))
    print('  簇%-5d %3d张 %2d页  %s'
          % (cid, len(mem[cid]), len(pages_of_cluster(cid)),
             '、'.join('%s %d页(lift %.1f)' % (k, v[0], v[1]) for k, v in top)
             or '（无名字线索）'))

L = ['# 未确认簇的「剧情名字共现」线索\n',
     '**方法**：簇成员落在若干页上；统计这些页的剧情文本（页摘要 + OCR 对白）里'
     '出现的名字，用 lift = P(名字|该簇的页) / P(名字|全库页) 衡量富集。\n',
     '\n## ⚠️ 一、先在已确认簇上验证 —— **这个方法不成立**\n',
     '\n| 簇 | 真值 | 页数 | 名字线索 top（出现页数 × lift） | 首位是否命中 |',
     '|---|---|---|---|---|']
for cid, truth in CONF.items():
    Lk = lift_of(cid)
    top = sorted(Lk.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
    hit = '✓ 命中' if top and top[0][0] == truth else '✗ 错'
    L.append('| %d | **%s** | %d | %s | %s |'
             % (cid, truth, len(pages_of_cluster(cid)),
                '、'.join('%s %d页(%.1f)' % (k, v[0], v[1]) for k, v in top), hit))
L.append('\n- 簇 1294 真值是**清凝**，但首位线索是「狗哥」（10 页 ×4.0），'
         '清凝只排第三（13 页 ×2.3）。')
L.append('- 簇 1346/1108 真值是**老君**，首位却是「郑先生」（只 1 页，lift 被小样本放大）'
         '和「玄离」。')
L.append('- 原因很清楚：**剧情文本提的是"这一场在讨论谁"，不是"画面里画的是谁"。**'
         '有清凝出场的页里，恰恰因为大家在议论罗小黑/狗哥，狗哥的名字出现得更多。')
L.append('- 低支持度（1–2 页）的名字 lift 会被极度放大，纯噪声。\n')
L.append('\n## 二、未确认大簇的名字线索（仅作参考，方法已验证不成立）\n')
L.append('\n| 簇 | 张数 | 页数 | 名字线索（出现页数 / lift） |')
L.append('|---|---|---|---|')
for cid, n, np_, top in rows:
    L.append('| %d | %d | %d | %s |'
             % (cid, n, np_,
                '、'.join('%s %d(%.1f)' % (k, v[0], v[1]) for k, v in top)
                or '（无）'))
io.open('chars/头图聚类/簇名字线索.md', 'w', encoding='utf-8').write('\n'.join(L))
print('\n-> chars/头图聚类/簇名字线索.md')
