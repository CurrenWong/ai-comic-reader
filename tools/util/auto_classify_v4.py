# -*- coding: utf-8 -*-
"""待命名簇自动归类 v4：文件级人物签名 + 留一验证 + 候选打分 + 人工确认页。

为什么改文件级：
  · 簇表 clusters_v2 只覆盖 3185 个头图，清凝的 77 张一张都不在里面，
    簇级打分对她恒为无效（v3 的签名是空的）
  · 但每个头图都有 VLM 描述（heads_full.jsonl），从描述里就能解析出
    发色/瞳色/饰件/耳形/配饰 —— 四个人都齐

验证用**文件级留一**：拿每张图跟「三个人的档案」比，看能不能判回本人。
671 张全覆盖（含清凝），这才是这套规则的真实准确率。
"""
import io
import json
import os
import re
import sys
from collections import Counter

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

PEOPLE = ['老君', '无限', '玄离', '清凝']
COLOR = ['蓝', '黑', '棕', '褐', '金', '银', '白', '灰', '绿', '红', '紫', '青', '粉']
FIELD_W = {'hair': 3.0, 'eyes': 2.0, 'wear': 1.5, 'ears': 2.0, 'acc': 1.5,
           'beard': 2.0, 'mark': 1.5, 'silver': 1.0}
WEAR_KW = ['头带', '头巾', '绑带', '发带', '额带', '帽', '发髻', '围裙', '铠甲', '长袍',
           '黑衣', '白衣', '红衣', '蓝衣']
EAR_KW = ['尖耳', '兽耳', '耳环', '耳饰', '耳坠', '大圆', '圆环']
ACC_KW = ['项链', '红绳', '颈圈', '眼镜', '面罩', '水珠', '耳饰', '额饰', '发饰', '银珠']
BEARD_KW = ['胡须', '络腮胡', '胡子', '白须', '长须', '须']
MARK_KW = ['额间', '印记', '眉间', '水珠', '额纹', '纹饰', '水滴']
SILVER_KW = ['银', '月白']

RE_HAIR = re.compile(r'(深|浅|墨)?([' + ''.join(COLOR) + r'])(色)?\s*[^，。；]{0,4}?(发|头发)')
RE_EYE = re.compile(r'(深|浅|墨)?([' + ''.join(COLOR) + r'])(色)?\s*(瞳|眼|眸)')


def parse_desc(d):
    """从描述里解析结构化属性。"""
    p = {'hair': '', 'eyes': '', 'wear': [], 'ears': [], 'acc': [],
         'beard': [], 'mark': [], 'silver': []}
    if not d:
        return p
    m = RE_HAIR.search(d)
    if m:
        p['hair'] = m.group(2)
    m = RE_EYE.search(d)
    if m:
        p['eyes'] = m.group(2)
    p['wear'] = [k for k in WEAR_KW if k in d]
    p['ears'] = [k for k in EAR_KW if k in d]
    p['acc'] = [k for k in ACC_KW if k in d]
    p['beard'] = [k for k in BEARD_KW if k in d]
    p['mark'] = [k for k in MARK_KW if k in d]
    p['silver'] = [k for k in SILVER_KW if k in d]
    return p


def prof_of(files, desc_of):
    c = {'hair': Counter(), 'eyes': Counter()}
    for k in ('wear', 'ears', 'acc', 'beard', 'mark', 'silver'):
        c[k] = Counter()
    for f in files:
        p = parse_desc(desc_of.get(f, ''))
        if p['hair']:
            c['hair'][p['hair']] += 1
        if p['eyes']:
            c['eyes'][p['eyes']] += 1
        for k in ('wear', 'ears', 'acc', 'beard', 'mark', 'silver'):
            c[k].update(p[k])
    return c


def cos_cnt(a, b):
    va = np.array([a.get(k, 0) for k in set(a) | set(b)], dtype=float)
    vb = np.array([b.get(k, 0) for k in set(a) | set(b)], dtype=float)
    na, nb = np.linalg.norm(va), np.linalg.norm(vb)
    return float(va @ vb / (na * nb)) if na and nb else 0.0


def profile_score(pq, pc):
    """人物档案 pq vs 簇档案 pc → (总分, 明细)"""
    s = 0.0
    det = {}
    for k, w in FIELD_W.items():
        v = cos_cnt(pq[k], pc[k])
        det[k] = round(v, 3)
        s += w * v
    s /= sum(FIELD_W.values())
    return s, det


# ---------------- 读数据 ----------------
clusters = {c['id']: c for c in json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))}
pf = json.load(open('data/names_k_files.json', encoding='utf-8'))
desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of.setdefault(h['file'], h.get('desc') or '')
        page_of.setdefault(h['file'], int(r['page']))

emb = np.load('data/tmp/emb_clipvitbasepatch32.npy')
efiles = json.load(open('data/tmp/emb_clipvitbasepatch32.json', encoding='utf-8'))
eidx = {f: i for i, f in enumerate(efiles)}
E = emb / np.linalg.norm(emb, axis=1, keepdims=True)


def centroid(files):
    ids = [eidx[f] for f in files if f in eidx]
    if not ids:
        return None
    c = E[ids].mean(axis=0)
    return c / (np.linalg.norm(c) + 1e-9)


# ---------------- 人物档案 ----------------
P = {}
for p in PEOPLE:
    fs = pf.get(p, [])
    P[p] = {'files': fs, 'prof': prof_of(fs, desc_of), 'cent': centroid(fs)}
    top = {k: [w for w, _ in v.most_common(3)] for k, v in P[p]['prof'].items()}
    print('%-4s %3d 张  发%s 瞳%s 佩%s 耳%s 配%s'
          % (p, len(fs), top['hair'], top['eyes'], top['wear'], top['ears'], top['acc']))

# ---------------- 文件级留一验证 ----------------
def loo_eval(w_emb):
    ok = 0
    tot = 0
    per = {p: [0, 0] for p in PEOPLE}
    for p in PEOPLE:
        files = P[p]['files']
        for f in files:
            cf = prof_of([f], desc_of)
            cc = centroid([f])
            best, bs = None, -9
            for q in PEOPLE:
                others = [x for x in P[q]['files'] if x != f]
                if not others:
                    continue
                s, _ = profile_score(prof_of(others, desc_of), cf)
                if w_emb and cc is not None and P[q]['cent'] is not None:
                    s += w_emb * max(0.0, float(cc @ P[q]['cent']) - 0.75) / 0.25
                if s > bs:
                    best, bs = q, s
            tot += 1
            per[p][1] += 1
            if best == p:
                ok += 1
                per[p][0] += 1
    return ok / max(1, tot), per


print('\n文件级留一验证（671 张，逐张与四人档案比）')
best_cfg = None
for w_emb in (0.0, 0.1, 0.2, 0.35, 0.5, 0.7):
    acc, per = loo_eval(w_emb)
    print('  嵌入权重 %.2f → 准确率 %.1f%%   %s'
          % (w_emb, acc * 100,
             '  '.join('%s %d/%d' % (p, per[p][0], per[p][1]) for p in PEOPLE)))
    if best_cfg is None or acc > best_cfg[1]:
        best_cfg = (w_emb, acc, per)
W_EMB = best_cfg[0]
print('  采用嵌入权重 %.2f（准确率 %.1f%%）' % (W_EMB, best_cfg[1] * 100))
acc, per = best_cfg[1], best_cfg[2]
for p in PEOPLE:
    print('    %-4s %d/%d = %.1f%%' % (p, per[p][0], per[p][1],
                                       per[p][0] / max(1, per[p][1]) * 100))

# ---------------- 簇级候选 ----------------
named_files = {f for fs in pf.values() for f in fs}
out = []
for cid, c in clusters.items():
    if c['n'] < 6:
        continue
    fs = [f for f in c['files'] if f not in named_files]
    if len(fs) < 6:
        continue
    cp = prof_of(fs, desc_of)
    cc = centroid(fs)
    scores, det = {}, {}
    for p in PEOPLE:
        s, d = profile_score(P[p]['prof'], cp)
        if cc is not None and P[p]['cent'] is not None:
            d['emb'] = round(float(cc @ P[p]['cent']), 3)
            s += W_EMB * max(0.0, d['emb'] - 0.75) / 0.25
        scores[p] = s
        det[p] = d
    rank = sorted(scores.items(), key=lambda kv: -kv[1])
    top, second = rank[0], rank[1]
    margin = top[1] - second[1]
    conf = '低' if (top[1] < 0.45 or margin < 0.03) else ('中' if margin < 0.08 else '高')
    out.append({
        'id': cid, 'n': c['n'], 'pages': len(c['pages']),
        'files': fs[:8], 'descs': [desc_of.get(f, '') for f in fs[:8]],
        'desc': (c.get('descs') or [''])[0],
        'prof': {k: [w for w, _ in v.most_common(3)] for k, v in cp.items()},
        'scores': {p: round(v, 3) for p, v in scores.items()},
        'detail': det, 'top': top[0], 'top_score': round(top[1], 3),
        'second': second[0], 'margin': round(margin, 3), 'conf': conf,
    })

out.sort(key=lambda r: (-r['top_score'], r['id']))
print('\n候选 %d 个，置信 %s' % (len(out), dict(Counter(r['conf'] for r in out))))
print('top1 分布 %s' % dict(Counter(r['top'] for r in out)))
json.dump({'loo_acc': round(acc, 4), 'loo_per': {p: per[p] for p in PEOPLE},
           'w_emb': W_EMB, 'candidates': out},
          open('data/tmp/candidates_v4.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
for r in out[:20]:
    print('  %-6s %2d张/%2d页 %s %-4s %.3f (次 %s %.3f) %s'
          % (r['id'], r['n'], r['pages'], r['conf'], r['top'], r['top_score'],
             r['second'], r['scores'][r['second']], r['desc'][:24]))
