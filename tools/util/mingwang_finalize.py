# -*- coding: utf-8 -*-
"""补齐明王的 entries/n/page_count 字段（与四人 schema 一致），并把渲染脚本改活。
① 明王 entries：从 heads.jsonl 取 desc（覆盖不到就留空）
② 重渲染 chars/真值表.md 与 chars/真值表.png
③ 5 类留一交叉验证：加入明王后各角色 1-NN 自洽率
"""
import io
import json
import os
import re
import subprocess
import sys

os.chdir(r'D:\Project\AI_comic_reader')
T = 'data/truth_final.json'
t = json.load(io.open(T, encoding='utf-8'))

# --- ① 补 schema ---
desc = {}
for l in io.open('data/heads.jsonl', encoding='utf-8'):
    r = json.loads(l)
    for h in r['heads']:
        desc[os.path.basename(h['file'])] = h.get('desc', '')
MW = '明王'
if MW in t['person']:
    files = t['person'][MW]['files']
    files.sort(key=lambda f: tuple(int(x) for x in
                                   os.path.basename(f)[:-4].split('_')[:2]))
    pgs = sorted({int(os.path.basename(f)[:-4].split('_')[0]) for f in files})
    t['person'][MW]['files'] = files
    t['person'][MW]['entries'] = [
        {'file': f, 'person': MW,
         'page': int(os.path.basename(f)[:-4].split('_')[0]),
         'desc': desc.get(os.path.basename(f), ''),
         'source': '卡片直检top30(用户2207131ceb确认)',
         'confirmed_panel': False} for f in files]
    t['person'][MW]['n'] = len(files)
    t['person'][MW]['pages'] = pgs
    t['person'][MW]['page_count'] = len(pgs)
    t['total'] = sum(len(v.get('files', [])) for v in t['person'].values())
    t['note'] = ('唯一真值表（只用 heads_v4 + 4 张上传参考图）：'
                 + ' / '.join('%s %d' % (k, len(v.get('files', [])))
                              for k, v in t['person'].items())
                 + ' = %d。' % t['total'])
    json.dump(t, io.open(T, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('明王：n=%d  pages=%d  page_count=%d'
          % (t['person'][MW]['n'], len(pgs), t['person'][MW]['page_count']))
    print('日人合计 %d：%s' % (t['total'], t['note']))

# --- ② 渲染脚本改活并重跑 ---
for p in ['tools/util/render_truth_md.py', 'tools/util/render_truth_final.py']:
    s = io.open(p, encoding='utf-8').read()
    if "PEOPLE = ['清凝', '老君', '无限', '玄离']" in s:
        s2 = s.replace("PEOPLE = ['清凝', '老君', '无限', '玄离']",
                       "final0 = json.load(open('data/truth_final.json', encoding='utf-8'))\n"
                       "PEOPLE = list(final0['person'].keys())  # 动态：加角色不用改代码")
        io.open(p, 'w', encoding='utf-8').write(s2)
        print('  已改活 %s' % p)
for p in ['tools/util/render_truth_md.py', 'tools/util/render_truth_final.py']:
    r = subprocess.run([sys.executable, p], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    print('  %s -> rc=%s  %s' % (os.path.basename(p), r.returncode,
                                 (r.stdout or '').strip()[-200:]))
    if r.returncode:
        print('   stderr: %s' % (r.stderr or '')[-500:])

# --- ③ 5 类留一交叉验证 ---
import numpy as np
heads = sorted('chars/temp/heads_v4/' + f
               for f in os.listdir('chars/temp/heads_v4') if f.endswith('.jpg'))
hidx = {os.path.basename(h): i for i, h in enumerate(heads)}
e = np.load('data/tmp/emb_siglipbasepatch16224.npy')
f = [x.replace('\\', '/') for x in json.load(io.open(
    'data/tmp/emb_siglipbasepatch16224.json', encoding='utf-8'))]
ex = 'data/tmp/emb_extra_siglipbasepatch16224.npy'
if os.path.exists(ex):
    e = np.vstack([e, np.load(ex)])
    f += [x.replace('\\', '/') for x in json.load(io.open(
        ex.replace('.npy', '.json'), encoding='utf-8'))]
idx = {k: i for i, k in enumerate(f)}
Xb = np.array([e[idx[h]] for h in heads])
Xe = np.load('data/tmp/emb_eva02_r224.npy')
ef = json.load(io.open('data/tmp/emb_eva02_r224.json', encoding='utf-8'))
eidx = {k: i for i, k in enumerate(ef)}
Xe = np.array([Xe[eidx[h]] for h in heads])
norm = lambda A: A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
XF = np.hstack([norm(Xb), norm(Xe)])

labs, vecs = [], []
for p, v in t['person'].items():
    for fn in v['files']:
        b = os.path.basename(fn)
        if b in hidx:
            labs.append(p)
            vecs.append(XF[hidx[b]])
Z = np.array(vecs)
S = Z @ Z.T
np.fill_diagonal(S, -9)
nn = S.argmax(1)
labs = np.array(labs)
print('\n=== 5 类留一 1-NN（融合空间）===')
tot = 0
for p in t['person']:
    m = labs == p
    ok = int((labs[nn][m] == p).sum())
    tot += ok
    conf = {}
    for bad in labs[m][labs[nn][m] != p]:
        conf[bad] = conf.get(bad, 0) + 1
    print('  %-4s %2d/%2d = %.0f%%  误判去向 %s'
          % (p, ok, int(m.sum()), 100 * ok / m.sum(), conf or '{}'))
print('  合计 %d/%d = %.1f%%' % (tot, len(labs), 100 * tot / len(labs)))
# 明王 ↔ 无限 单独看
mw = [i for i in range(len(labs)) if labs[i] == '明王']
wx = [i for i in range(len(labs)) if labs[i] == '无限']
print('  明王→无限 %d/%d；无限→明王 %d/%d'
      % (int(sum(labs[nn[i]] == '无限' for i in mw)), len(mw),
         int(sum(labs[nn[i]] == '明王' for i in wx)), len(wx)))
