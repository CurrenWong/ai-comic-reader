# -*- coding: utf-8 -*-
"""出 v2 簇的核对拼图：每格带判定徽章（人名+置信度）+ 已确认描绿边，
同簇内按判定分组排列 → 一眼看出"这个簇里是不是混了不同的人"。
"""
import io
import json
import os
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
H4 = 'chars/temp/heads_v4/'
PEOPLE = ['清凝', '老君', '无限', '玄离']
COLOR = {'清凝': (30, 100, 220), '老君': (200, 40, 40),
         '无限': (20, 150, 90), '玄离': (130, 60, 190)}
COLS, ROWS = 12, 6
PER = COLS * ROWS
CELL = 150
OUT = os.environ.get('SHEET_DIR', 'chars/头图聚类/v3')
CF = os.environ.get('CLUSTER_FILE', 'data/clusters/heads_v3_t016_eva02split.json')
TF = os.environ.get('TRUTH_FILE', 'data/truth_v3.json')
os.makedirs(OUT, exist_ok=True)
F_TITLE = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)
F_CAP = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 12)
F_BADGE = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 13)

# ---------- 1. 全库逐张判定（融合分类器） ----------
if os.path.exists('data/tmp/pred_fused.npy'):
    pred = np.load('data/tmp/pred_fused.npy')
    confa = np.load('data/tmp/pred_conf.npy')
    print('复用已存判定结果')
else:
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
    f = [x.replace('\\', '/') for x in json.load(io.open(
        'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
    ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
    if os.path.exists(ex):
        e = np.vstack([e, np.load(ex)])
        f += [x.replace('\\', '/') for x in json.load(io.open(
            ex.replace('.npy', '.json'), encoding='utf-8'))]
    idx = {k: i for i, k in enumerate(f)}
    heads = sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg'))
    Xb = np.array([e[idx[k]] for k in heads])
    Xe = np.load('data/tmp/emb_eva02_r224.npy')
    ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
    eidx = {k: i for i, k in enumerate(ef)}
    Xe = np.array([Xe[eidx[k]] for k in heads])
    norm = lambda X: X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    X = np.hstack([norm(Xb), norm(Xe)])
    final = json.load(io.open('data/truth_final.json', encoding='utf-8'))
    who = {}
    for p in PEOPLE:
        for en in final['person'][p]['entries']:
            k = en['file'].replace('\\', '/')
            if k in idx:
                who[k] = p
    lab = [i for i, k in enumerate(heads) if k in who]
    y = np.array([who[heads[i]] for i in lab])
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000, C=0.05))
    clf.fit(X[lab], y)
    pr = clf.predict_proba(X)
    pred = np.array(clf.classes_)[pr.argmax(1)]
    confa = pr.max(1)
    np.save('data/tmp/pred_fused.npy', pred)
    np.save('data/tmp/pred_conf.npy', confa)
    print('逐张判定完成（%d 张）' % len(pred))

v2 = json.load(io.open(CF, encoding='utf-8'))

tv2 = json.load(io.open(TF, encoding='utf-8'))
file2c = {f: cid for cid, c in v2['clusters'].items() for f in c['files']}
predmap = {os.path.basename(k): pred[i] for i, k in enumerate(
    sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg')))}
confmap = {os.path.basename(k): float(confa[i]) for i, k in enumerate(
    sorted(H4 + os.path.basename(p) for p in os.listdir(H4) if p.endswith('.jpg')))}
confirmed = {f for cid, v in tv2['clusters'].items() for f in v['files']}

MIN = int(os.environ.get('MIN_SIZE', '6'))
targets = [(cid, c) for cid, c in v2['clusters'].items() if c['size'] >= MIN]
targets.sort(key=lambda kv: -kv[1]['size'])
print('待出图簇 %d 个（size ≥ %d）' % (len(targets), MIN))


def build(cid, c):
    files = c['files']
    votes = Counter(predmap.get(f, '?') for f in files)
    order = [p for p, _ in votes.most_common()]
    # 判定分组：多数在前，组内按置信度降序
    files_sorted = sorted(files, key=lambda f: (order.index(predmap.get(f, '?')),
                                                -confmap.get(f, 0)))
    base = os.path.join(OUT, '簇%04d_%d张.jpg' % (int(cid), c['size']))
    root, ext = os.path.splitext(base)
    n_pages = max(1, (len(files_sorted) + PER - 1) // PER)
    lab_votes = ' '.join('%s%d' % (k, v) for k, v in votes.most_common())
    mixed = len([v for v in votes.values() if v >= 1]) > 1
    for i in range(n_pages):
        chunk = files_sorted[i * PER:(i + 1) * PER]
        rows_n = (len(chunk) + COLS - 1) // COLS
        im = Image.new('RGB', (COLS * CELL, rows_n * (CELL + 36) + 30), (255, 255, 255))
        d = ImageDraw.Draw(im)
        title = ('v2 簇 #%s ｜ %d 张 ｜ 自动判定 %s（%s）｜ 置信 %.2f ｜ %s ｜ '
                 '已确认 %d 张 ｜ 第 %d/%d 页 第 %d–%d 张 共 %d 张'
                 % (cid, c['size'], votes.most_common(1)[0][0], lab_votes,
                    c['auto_conf'],
                    '⚠ 簇内有 %d 种判定，需人眼确认' % len(votes) if mixed else '单一判定',
                    tv2['clusters'][cid]['confirmed_n'],
                    i + 1, n_pages, i * PER + 1, i * PER + len(chunk), len(files_sorted)))
        d.text((6, 5), title, fill=(150, 0, 0), font=F_TITLE)
        for k, f in enumerate(chunk):
            x, y = (k % COLS) * CELL, 30 + (k // COLS) * (CELL + 36)
            t = Image.open(H4 + f).convert('RGB')
            t.thumbnail((CELL - 6, CELL - 6))
            im.paste(t, (x + 3, y + 2))
            p = predmap.get(f, '?')
            col = COLOR.get(p, (120, 120, 120))
            if f in confirmed:
                d.rectangle([x + 3, y + 2, x + 3 + t.width, y + 2 + t.height],
                            outline=(0, 170, 0), width=3)
            d.rectangle([x + 3, y + 2, x + 3 + 34, y + 20], fill=col)
            d.text((x + 8, y + 3), p[0], fill=(255, 255, 255), font=F_BADGE)
            d.text((x + 40, y + 3), '%.2f' % confmap.get(f, 0), fill=col, font=F_BADGE)
            d.text((x + 3, y + CELL + 4), os.path.basename(f)[:9],
                   fill=(90, 90, 90), font=F_CAP)
            d.text((x + 3, y + CELL + 18), p, fill=col, font=F_CAP)
        p = base if n_pages == 1 else '%s_p%d%s' % (root, i + 1, ext)
        im.save(p, quality=90)
    return base, n_pages, votes


made = []
for cid, c in targets:
    base, np_, votes = build(cid, c)
    made.append((int(cid), c['size'], np_, base))
print('共生成 %d 张图' % len(made))
for cid, size, np_, base in made[:20]:
    print('   簇%-4d %4d 张 %d 页  %s' % (cid, size, np_, base))
json.dump([{'cluster': c, 'size': s, 'pages': p, 'path': b} for c, s, p, b in made],
          io.open('data/tmp/v2_sheets.json', 'w', encoding='utf-8'), ensure_ascii=False,
          indent=1)
