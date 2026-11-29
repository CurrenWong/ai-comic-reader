# -*- coding: utf-8 -*-
"""用 OCR 台词做词频，找出「主要角色」候选。

流程：
① 汇总全部 1028 页的 OCR 文本行
② jieba 分词 + 词性标注，抽人名（nr）/专名（nz）
③ 暴力 n-gram 兜底（2–3 字、出现 ≥8 次、排除常用词）
④ 同形词处理：如「无限」既是角色名又是常用词 → 看上下文
⑤ 每个名字 → 出现页码 → 那些页上有多少头图（用于后续圈人）
"""
import io
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

# ---------- ① 汇总文本 ----------
rows = [json.loads(l) for l in io.open('data/ocr.jsonl', encoding='utf-8')]
pages = []
for r in rows:
    txt = ' '.join((x.get('text') or '').strip() for x in (r.get('lines') or []))
    pages.append({'page': r['page'], 'file': r.get('file', ''), 'text': txt,
                  'n': len(r.get('lines') or [])})
alltext = '\n'.join(p['text'] for p in pages if p['text'])
tot_lines = sum(p['n'] for p in pages)
print('页 %d，有文字页 %d，文本行 %d，字符 %d'
      % (len(pages), sum(1 for p in pages if p['text'].strip()), tot_lines,
         len(alltext)))

# ---------- ② jieba ----------
try:
    import jieba.posseg as pseg
except Exception:
    print('装 jieba ...')
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'jieba'],
                   timeout=600)
    import jieba.posseg as pseg
import jieba
jieba.setLogLevel(20)

word = Counter()
pref = Counter()          # 词性统计
where = defaultdict(list)      # 名字 → 页码
for p in pages:
    if not p['text'].strip():
        continue
    for w, f in pseg.cut(p['text']):
        if len(w) < 2:
            continue
        word[w] += 1
        pref[f] += 1
        where[w].append(p['page'])
print('\n词性分布 top12：%s' % pref.most_common(12))

NR = [(w, c) for (w, c), f in zip(word.items(), [None] * len(word))
      if False]  # 占位
NR = [(w, c) for w, c in word.most_common(4000)]
print('\n=== 人名（jieba 词性 nr/nz）出现 ≥5 次 ===')
pos = {}
for p in pages:
    if not p['text'].strip():
        continue
    for w, f in pseg.cut(p['text']):
        if f in ('nr', 'nz', 'nrt', 'nrf') and len(w) >= 2:
            pos.setdefault(w, [0, f])
            pos[w][0] += 1
for w, (c, f) in sorted(pos.items(), key=lambda z: -z[1][0])[:30]:
    print('  %-8s %-4s %4d 次' % (w, f, c))

# ---------- ③ 暴力 n-gram 兜底 ----------
STOP = set('你们 我们 他们 她们 什么 怎么 这里 那里 已经 可是 不会 不是 真的 现在 '
           '一起 知道 可以 这个 那个 一个 没有 就是 还是 因为 所以 但是 如果 只是 '
           '时候 地方 东西 事情 感觉 应该 必须 当然 果然 居然 竟然 到底 难道 怎么 '
           '这样 那样 一样 有点 非常 特别 果然 既然 即使 虽然 然后 接着 突然 立刻 '
           '谢谢 对不 不好 好的 是啊 不是 你好 再见 大家 各位 师父 师姐 师兄 小弟 '
           '哈哈 嘿嘿 呵呵 呜呜 啊啊 哎呀 哦哦 嗯嗯'.split())
cnt = Counter()
for p in pages:
    t = p['text']
    for n in (2, 3):
        for i in range(len(t) - n + 1):
            s = t[i:i + n]
            if re.fullmatch(r'[\u4e00-\u9fff]+', s) and s not in STOP:
                cnt[s] += 1
print('\n=== 2–3 字高频串（≥12 次，排除常用词）===')
for s, c in cnt.most_common(40):
    if c >= 12:
        print('  %-6s %4d 次   例：%s' % (s, c,
              next((p['text'][:40] for p in pages if s in p['text']), '')))

# ---------- ④ 已知名字的同形词检查 ----------
KNOWN = ['清凝', '老君', '无限', '玄离', '皇受', '阿根', '罗小黑', '小黑']
print('\n=== 已知/候选名字的出现情况（含上下文示例）===')
for k in KNOWN:
    n = alltext.count(k)
    if not n:
        continue
    ex = []
    for p in pages:
        if k in p['text']:
            i = p['text'].index(k)
            ex.append('p%d:%s' % (p['page'], p['text'][max(0, i - 10):i + 12]))
        if len(ex) >= 3:
            break
    print('  %-6s %4d 次 ｜ %s' % (k, n, '  ｜  '.join(ex)))

# ---------- ⑤ 名字 → 页码 → 头图 ----------
heads = os.listdir('chars/temp/heads_v4') if os.path.isdir('chars/temp/heads_v4') else []
bypage = Counter()
for h in heads:
    bypage[int(h.split('_')[0])] += 1
print('\n=== 名字出现的页 → 那些页上的头图数（前 8 个名字）===')
cand = [w for w, c in cnt.most_common(60) if c >= 12 and len(w) == 2][:8] + KNOWN[:4]
for k in dict.fromkeys(cand):
    pgs = sorted({p['page'] for p in pages if k in p['text']})
    if not pgs:
        continue
    nh = sum(bypage.get(x, 0) for x in pgs)
    print('  %-6s 出现 %3d 页，这些页上头图 %4d 张 ｜ 页码例 %s'
          % (k, len(pgs), nh, pgs[:8]))
json.dump({'word_top': word.most_common(300),
           'names': {w: c for w, (c, f) in pos.items()},
           'where': {k: v[:200] for k, v in where.items() if len(v) > 5}},
          io.open('data/tmp/ocr_words.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n-> data/tmp/ocr_words.json')
