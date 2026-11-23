# -*- coding: utf-8 -*-
"""用新种子重建真值表（v2）。

种子：data/truth_seeds.json（每人 10 张最可靠头图）
做法：
  ① 每人的属性档案（发色/瞳色/佩饰/耳形…）由 10 张种子聚合
  ② CLIP 簇心由 10 张种子聚合
  ③ 全量头图逐张打分 → 归属 + 分数 + 与次选分差
  ④ 留一验证：用剩下 9 张种子判这一张，量出真实准确率
输出：data/truth_v2.json、chars/真值表v2.md、data/tmp/truth_v2.jpg
"""
import io
import json
import os
import re
import sys
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

PEOPLE = ['清凝', '老君', '无限', '玄离']
COLOR = ['蓝', '黑', '棕', '褐', '金', '银', '白', '灰', '绿', '红', '紫', '青', '粉']
RE_HAIR = re.compile(r'(深|浅|墨)?([' + ''.join(COLOR) + r'])(色)?\s*[^，。；]{0,4}?(发|头发)')
RE_EYE = re.compile(r'(深|浅|墨)?([' + ''.join(COLOR) + r'])(色)?\s*(瞳|眼|眸)')
FIELD_W = {'hair': 3.0, 'eyes': 2.0, 'wear': 1.5, 'ears': 2.0, 'acc': 1.5,
           'beard': 2.0, 'mark': 1.5, 'silver': 1.0}
WEAR_KW = ['头带', '头巾', '绑带', '发带', '额带', '帽', '发髻', '围裙', '铠甲', '长袍',
           '黑衣', '白衣', '红衣', '蓝衣',
           # 老君（黑带）vs 无限（白带/白纹）的关键区分，必须进属性表
           '白带', '黑带', '白纹', '黑纹', '绷带', '布带', '白色头带', '白色发带',
           '黑色发带', '白色布带']
EAR_KW = ['尖耳', '兽耳', '耳环', '耳饰', '耳坠', '大圆耳环', '圆环']
ACC_KW = ['项链', '红绳', '颈圈', '眼镜', '面罩', '水珠', '耳饰', '额饰', '发饰', '银珠',
          '银饰', '银链']
BEARD_KW = ['胡须', '络腮胡', '胡子', '白须', '长须']
MARK_KW = ['额间', '印记', '眉间', '水珠', '额纹', '纹饰', '水滴']
SILVER_KW = ['银', '月白']


def parse(d):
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
        p = parse(desc_of.get(f, ''))
        if p['hair']:
            c['hair'][p['hair']] += 1
        if p['eyes']:
            c['eyes'][p['eyes']] += 1
        for k in ('wear', 'ears', 'acc', 'beard', 'mark', 'silver'):
            c[k].update(p[k])
    return c


def cos_cnt(a, b):
    keys = set(a) | set(b)
    va = np.array([a.get(k, 0) for k in keys], dtype=float)
    vb = np.array([b.get(k, 0) for k in keys], dtype=float)
    na, nb = np.linalg.norm(va), np.linalg.norm(vb)
    return float(va @ vb / (na * nb)) if na and nb else 0.0


# ---------------- 读数据 ----------------
seeds = json.load(open('data/truth_seeds.json', encoding='utf-8'))
desc_of, page_of = {}, {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        desc_of[h['file']] = h.get('desc') or ''
        page_of[h['file']] = int(r['page'])

HEAD_DIR = 'chars/temp/heads_v4'
all_files = sorted(HEAD_DIR + '/' + f for f in os.listdir(HEAD_DIR) if f.endswith('.jpg'))

emb = np.load('data/tmp/emb_clipvitbasepatch32.npy')
efiles = json.load(open('data/tmp/emb_clipvitbasepatch32.json', encoding='utf-8'))
eidx = {f: i for i, f in enumerate(efiles)}
E = emb / np.linalg.norm(emb, axis=1, keepdims=True)


def cent(files):
    ids = [eidx[f] for f in files if f in eidx]
    if not ids:
        return None
    c = E[ids].mean(axis=0)
    return c / (np.linalg.norm(c) + 1e-9)


seed_files = {p: [it['file'] for it in seeds[p]] for p in PEOPLE}

# ---------------- 留一验证 ----------------
def classify(f, sign_prof, sign_cent, w_emb):
    pc = prof_of([f], desc_of)
    c1 = cent([f])
    sc = {}
    for p in PEOPLE:
        s = 0.0
        for k, w in FIELD_W.items():
            s += w * cos_cnt(pc[k], sign_prof[p][k])
        s /= sum(FIELD_W.values())
        if w_emb and c1 is not None and sign_cent[p] is not None:
            s += w_emb * max(0.0, float(c1 @ sign_cent[p]) - 0.75) / 0.25
        sc[p] = s
    return sc


print('留一验证（每张种子用其余 9 张判）')
best = None
loo_rows = []
for w_emb in (0.0, 0.1, 0.2, 0.35):
    ok = 0
    tot = 0
    per = {p: [0, 0] for p in PEOPLE}
    rows = []
    for p in PEOPLE:
        for i, f in enumerate(seed_files[p]):
            others = seed_files[p][:i] + seed_files[p][i + 1:]
            sp = {q: prof_of(seed_files[q] if q != p else others, desc_of)
                  for q in PEOPLE}
            sc = {q: cent(seed_files[q] if q != p else others) for q in PEOPLE}
            s = classify(f, sp, sc, w_emb)
            rank = sorted(s.items(), key=lambda kv: -kv[1])
            pred = rank[0][0]
            margin = rank[0][1] - (rank[1][1] if len(rank) > 1 else 0)
            tot += 1
            per[p][1] += 1
            rows.append((p, f, pred, rank[0][1], margin, pred == p))
            if pred == p:
                ok += 1
                per[p][0] += 1
    print('  嵌入权重 %.2f → %.1f%%   %s'
          % (w_emb, ok / tot * 100,
             '  '.join('%s %d/%d' % (p, per[p][0], per[p][1]) for p in PEOPLE)))
    if best is None or ok > best[1]:
        best = (w_emb, ok, per, tot, rows)
W_EMB = best[0]
print('采用嵌入权重 %.2f（准确率 %.1f%%）' % (W_EMB, best[1] / best[3] * 100))
for p in PEOPLE:
    print('    %-4s %d/%d = %.1f%%' % (p, best[2][p][0], best[2][p][1],
                                       best[2][p][0] / best[2][p][1] * 100))

# 阈值标定：用留一得分分布
rows = best[4]
correct = [r for r in rows if r[5]]
wrong = [r for r in rows if not r[5]]
max_wrong = max([r[3] for r in wrong] + [0.0])
T_AUTO = max(0.80, max_wrong + 0.01)      # 高于所有「判错」的最高分才算稳
T_REVIEW = 0.35                           # 其余候选下限
print('\n阈值标定：自动 ≥ %.3f（判错种子最高 %.3f）｜待审 ≥ %.3f'
      % (T_AUTO, max_wrong, T_REVIEW))

# ---------------- 全量归属 ----------------
sign_prof = {p: prof_of(seed_files[p], desc_of) for p in PEOPLE}
sign_cent = {p: cent(seed_files[p]) for p in PEOPLE}

RULES = json.load(open('data/tmp/seed_rules.json', encoding='utf-8'))
parsed = {f: parse(desc_of.get(f, '')) for f in all_files}


def allowed(person, f):
    """硬门禁：与选种同一套规则。"""
    r = RULES[person]
    d = desc_of.get(f, '')
    p = parsed[f]
    if p['hair'] and p['hair'] not in r['hair']:
        return False
    if p['eyes'] and p['eyes'] not in r['eye']:
        return False
    for k in r.get('deny', []):
        if k in d:
            return False
    if r.get('need') and not any(k in d for k in r['need']):
        return False
    return True


scores = {}
for f in all_files:
    sc = classify(f, sign_prof, sign_cent, W_EMB)
    ok = {p: v for p, v in sc.items() if allowed(p, f)}
    scores[f] = (sc, ok)

# 阈值：绝对分 + 与次选分差（阈值由上面留一分布标定）
THR = T_AUTO
MARGIN = 0.02
assign = {}
for f, (sc, ok) in scores.items():
    if not ok:
        assign[f] = (None, 0.0, 0.0, '未命名')
        continue
    rank = sorted(ok.items(), key=lambda kv: -kv[1])
    top = rank[0]
    second_v = rank[1][1] if len(rank) > 1 else 0.0
    margin = top[1] - second_v
    if top[1] >= THR and margin >= MARGIN:
        assign[f] = (top[0], round(top[1], 3), round(margin, 3), '自动')
    elif top[1] >= T_REVIEW:
        assign[f] = (top[0], round(top[1], 3), round(margin, 3), '待审')
    else:
        assign[f] = (None, round(top[1], 3), round(margin, 3), '未命名')

cnt = Counter(v[0] for v in assign.values() if v[0])
bucket = Counter(v[3] for v in assign.values())
print('\n全量 %d 张头图归属：%s' % (len(assign), dict(cnt)))
print('分档：%s' % dict(bucket))

pages = defaultdict(set)
for f, (p, s, m, b) in assign.items():
    if p:
        pages[p].add(page_of.get(f))
for p in PEOPLE:
    n = cnt.get(p, 0)
    print('  %-4s %4d 张 / %3d 页' % (p, n, len(pages[p])))

json.dump({'assign': {f: v for f, v in assign.items()},
           'seeds': seeds, 'w_emb': W_EMB,
           'loo': {p: best[2][p] for p in PEOPLE}},
          open('data/truth_v2.json', 'w', encoding='utf-8'), ensure_ascii=False)

# ---------------- 真值表 markdown ----------------
L = ['# 真值表 v2（基于 40 张人工种子重建）', '',
     '> 种子：data/truth_seeds.json（每人 10 张）',
     '> 留一准确率：%.1f%%（40 张种子互测）' % (best[1] / best[3] * 100), '',
     '| 人物 | 头图 | 页数 | 页码范围 |', '|---|---|---|---|']
for p in PEOPLE:
    pg = sorted(x for x in pages[p] if x)
    rng = ('p%d–p%d' % (pg[0], pg[-1])) if pg else '—'
    L.append('| %s | %d | %d | %s |' % (p, cnt.get(p, 0), len(pg), rng))
L += ['', '## 种子清单', '']
for p in PEOPLE:
    L.append('### %s' % p)
    L.append('')
    for it in seeds[p]:
        L.append('- p%s `%.2f` %s %s' % (it['page'], it['score'],
                                        '★' if it['confirmed_panel'] else ' ',
                                        it['desc']))
    L.append('')
io.open('chars/真值表v2.md', 'w', encoding='utf-8').write('\n'.join(L))

# ---------------- 归属抽样图 ----------------
CELL = 120
try:
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
    small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)
except Exception:
    font = small = ImageFont.load_default()

W = 200 + CELL * 14
H = (CELL + 40) * (len(PEOPLE) + 1)
sheet = Image.new('RGB', (W, H), (255, 255, 255))
d = ImageDraw.Draw(sheet)
y = 0
for p in PEOPLE + ['未命名']:
    fs = [f for f in all_files if assign[f][0] == (None if p=='未命名' else p)]
    step = max(1, len(fs) // 14)
    picked = fs[::step][:14]
    d.text((6, y + 6), p or '未命名', fill=(20, 20, 20), font=font)
    d.text((6, y + 32), '%d 张' % len(fs), fill=(110, 110, 110), font=small)
    x = 200
    for f in picked:
        if os.path.exists(f):
            im = Image.open(f).convert('RGB')
            im.thumbnail((CELL - 8, CELL - 8))
            sheet.paste(im, (x, y + 4))
        d.text((x + 2, y + CELL - 16), 'p%s' % page_of.get(f, 0),
               fill=(120, 120, 120), font=small)
        d.text((x + 2, y + CELL - 2), '%.2f' % assign[f][1],
               fill=(110, 110, 110), font=small)
        x += CELL
    d.line([(0, y + CELL + 32), (W, y + CELL + 32)], fill=(232, 232, 232))
    y += CELL + 40
sheet.save('data/tmp/truth_v2.jpg', quality=93)
print('-> data/tmp/truth_v2.jpg、data/truth_v2.json、chars/真值表v2.md')
