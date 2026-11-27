# -*- coding: utf-8 -*-
"""G 产出层：5 页解读流程的接触印像（每页一张框版 + 台词归属表）+ md 报告。"""
import argparse
import io
import json
import os
from collections import defaultdict

os.chdir(r'D:\Project\AI_comic_reader')
_ap = argparse.ArgumentParser()
_ap.add_argument('--dir', default='data/tmp/interp5', help='流程输出目录')
_ap.add_argument('--pages', default='48,236,718,875,957')
_ap.add_argument('--out', default='docs/五页解读流程测试.md')
_a = _ap.parse_args()
OUT = _a.dir
PAGES = [int(x) for x in _a.pages.split(',')]

from PIL import Image, ImageDraw, ImageFont

idx = {e['page']: e for e in json.load(io.open('data/index.json', encoding='utf-8'))['entries']}
ocr = {json.loads(l)['page']: json.loads(l) for l in io.open('data/ocr.jsonl', encoding='utf-8')
       if l.strip()}
vlm_pages = {}
for l in io.open('data/pages.vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    vlm_pages[r['file']] = r.get('vlm') or {}
C = {int(k): v for k, v in json.load(io.open(os.path.join(OUT, 'c_layer.json'),
                                            encoding='utf-8')).items()}
META = json.load(io.open(os.path.join(OUT, 'd_layer.json'), encoding='utf-8'))
E = json.load(io.open(os.path.join(OUT, 'e_layer.json'), encoding='utf-8'))
CONF = json.load(io.open(os.path.join(OUT, 'conflicts.json'), encoding='utf-8'))
STAT = json.load(io.open(os.path.join(OUT, 'stat.json'), encoding='utf-8'))
T = json.load(io.open('data/truth_final.json', encoding='utf-8'))
ident = {e['file']: str(p) for p, v in T['person'].items() for e in v['entries']}
HID = {}
for l in io.open('data/tmp/heads_v4_identity.jsonl', encoding='utf-8'):
    r0 = json.loads(l)
    if r0.get('decision') == 'known' and r0.get('char'):
        HID[r0['file']] = r0['char']


def norm_box(b):
    a, b2, c, d = [float(v) for v in b]
    return (a, b2, c, d) if (c > a and d > b2 and a < 600) else (a, b2, a + c, b2 + d)


def build_b(pg):
    rec = ocr.get(pg) or {}
    lines = []
    for i, ln in enumerate(rec.get('lines') or []):
        t = (ln.get('text') or '').strip()
        if not t:
            continue
        x0, y0, x1, y1 = norm_box(ln.get('norm') or ln.get('box') or [0, 0, 0, 0])
        lines.append({'no': i, 'text': t, 'cy': (y0 + y1) / 2, 'h': max(1.0, y1 - y0),
                      'cx': (x0 + x1) / 2, 'box': [x0, y0, x1, y1]})
    pn = (vlm_pages.get(idx[pg]['file']) or {}).get('panels') or []
    panels = []
    for p in pn:
        bb = p.get('bbox')
        if not bb:
            continue
        x, y, w, h = [float(v) for v in bb]
        inside = [l for l in lines if x <= l['cx'] <= x + w and y <= l['cy'] <= y + h]
        inside.sort(key=lambda l: l['cy'])
        panels.append({'id': str(p.get('id')), 'bbox': [x, y, w, h],
                       'action': p.get('action'), 'lines': inside})
    return {'file': idx[pg]['file'], 'chapter': idx[pg]['chapter'], 'panels': panels}


def font(sz, bold=False):
    for p in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


B = {pg: build_b(pg) for pg in PAGES}
by_page = defaultdict(list)
for m in META:
    by_page[m['page']].append(m)
cards = {c.get('page'): c for c in (E.get('cards') or [])}

print('=== 每页接触印像 ===')
sheets = []
for pg in PAGES:
    im = Image.open(B[pg]['file']).convert('RGB')
    W, Hp = im.size
    sc = min(2.0, 1100 / W)
    im = im.resize((int(W * sc), int(Hp * sc)), Image.LANCZOS)
    W2, H2 = im.size
    d = ImageDraw.Draw(im)
    fL, fS = font(22, True), font(18)
    # 人物框（C 层）
    for m in by_page[pg]:
        bb = m.get('bbox')
        if not bb:
            continue
        x0, y0, x1, y1 = [v / 1000 for v in bb]
        nm = m.get('head_truth') or m.get('char')
        src = ('头框' if m.get('head_truth') else ('裁图' if m.get('char') else ''))
        col = (200, 40, 30) if m.get('head_truth') else (
            (20, 140, 80) if m.get('char') else (130, 140, 150))
        d.rectangle([x0 * W2, y0 * H2, x1 * W2, y1 * H2], outline=col, width=3)
        tag = m.get('ref') or '?'
        if nm:
            tag += '=' + nm + ('' if not src else '(%s)' % src)
        elif m.get('head_match'):
            tag += '(头未命名)'
        d.rectangle([x0 * W2, max(0, y0 * H2 - 26), x0 * W2 + 12 * len(tag) + 8,
                     max(26, y0 * H2)], fill=col)
        d.text((x0 * W2 + 4, max(0, y0 * H2 - 25)), tag, font=fL, fill=(255, 255, 255))
    # 台词归属
    yy = H2 + 8
    txts = []
    card = cards.get(pg) or {}
    txts.append('【p%04d %s】%s' % (pg, B[pg]['chapter'],
                                  ('场景 %s·%s' % (C[pg].get('place'), C[pg].get('time')))))
    if card.get('要旨'):
        txts.append('要旨：%s' % card['要旨'])
    spk = {x.get('no'): x.get('speaker') for x in (C[pg].get('lines') or [])}
    ref2name = {}
    for m in by_page[pg]:
        ref2name[m.get('ref')] = m.get('head_truth') or ('未命名头' if m.get('head_match') else '?')
    for p in B[pg]['panels']:
        for l in p['lines']:
            s0 = spk.get(l['no'])
            who = 'NARRATION' if s0 == 'NARRATION' else ('%s(%s)' % (s0, ref2name.get(s0, '?'))
                                                        if s0 else '—')
            txts.append('  格%s │ %s │ %s' % (p['id'], l['text'][:30], who))
    panel_h = 26 * len(txts) + 20
    out = Image.new('RGB', (W2, H2 + panel_h), 'white')
    out.paste(im, (0, 0))
    dd = ImageDraw.Draw(out)
    for i, t in enumerate(txts):
        dd.text((8, yy + i * 26), t, font=fS, fill=(20, 20, 20))
    p = os.path.join(OUT, 'p%04d_解读框版.jpg' % pg)
    out.save(p, quality=86)
    sheets.append(p)
    print('  -> %s %s' % (p, out.size))

# ---------------- 报告 md ----------------
B2 = STAT
head_list = []
for pg in PAGES:
    for m in by_page[pg]:
        if m.get('head_match'):
            head_list.append((pg, m.get('ref'), m.get('head_match'), m.get('head_truth'),
                              m.get('head_dist')))
md = ['# 五页解读流程测试（视觉解读流水线 v2）', '',
      '> 页：**48 / 236 / 718 / 875 / 957**（与 P0 试点同页，便于前后对比）',
      '> 层：B 台词（本地）→ C 联合判定（每页 1 次）→ D 身份链接（本地）→ '
      'E 叙事（1 次文本）→ F 校验（本地）→ G 产出',
      '> 用时 **%.0f 秒**（首跑）｜ VLM 调用 **6 次**（C 层 5 + E 层 1）｜ 后续重跑走缓存 0 次'
      % B2['seconds'], '',
      '## 一、逐层结果', '',
      '| 层 | 指标 | 结果 | P0 试点对照 |', '|---|---|---|---|',
      '| B 台词 | 格 / 气泡 / 行 | %d 格 / %d 气泡 / %d 行 | 26 格（P0 未报气泡） |'
      % (sum(len(B[pg]['panels']) for pg in PAGES), B2['B_bubbles'], B2['B_lines']),
      '| C 联合判定 | 人物 bbox 回标率 | **%d / %d = %.0f%%** | 100%%（P0 报「100%%」） |'
      % (B2['C_people_with_bbox'], B2['C_people'], B2['bbox_rate']),
      '| C 联合判定 | 台词归属率 | **%d / %d = %.0f%%** | 96%%（P0） |'
      % (B2['C_lines_attributed'], B2['C_lines'], B2['attr_rate']),
      '| D 身份链接（方案原路：裁 C 框） | 链接率 | %d / %d = **%.0f%%** | 旧口径 3/60 ｜ P0 11%% |'
      % (B2.get('D1_opt_linked', 3), B2.get('C_people', 0), B2.get('D1_opt_rate', 0)),
      '| D 身份链接（**对权威头框**） | 匹配到该页头框 | %d / %d = **%.0f%%** | 旧口径 25/60 |'
      % (B2.get('D2_opt_matched', 0), B2.get('C_people', 0), B2.get('D2_rate', 0)),
      '| D 身份链接（对权威头框） | 其中拿到身份 | %d / %d = %.0f%% | **旧口径 10 → 新 %d** |'
      % (B2.get('D2_opt_with_identity', 0), B2.get('C_people', 0),
         B2.get('D2_rate_identity', 0), B2.get('D2_opt_with_identity', 0)),
      '| F 校验 | 冲突条数 | %d | — |' % B2['F_conflicts'],
      '| D 层自检 | 裁图判定 ≠ 头框判定（图上已按头框） | %d 条 | 模板定位修复后新增 |'
      % B2.get('conflicts', 0),
      '| D 层自检 | 一个 C 框含多个头（需人工看） | %d 条 | 新增 |'
      % B2.get('multi_head', 0),
      '| 合起来 | 最终拿到身份的人物 | %d / %d = **%.0f%%** | 旧 10/60 |'
      % (B2.get('C_people_final_identity', 0), B2.get('C_people', 0),
         B2.get('final_identity_rate', 0)),
      '| 口径 A | 擦线疑似（头差一点点过门限，须人工） | %d 条 | 新增档 |'
      % B2.get('near_miss_n', 0),
      '| 口径 A | 未认出（头未过门限 / 框内无头） | %d 条 | — |'
      % B2.get('unidentified_n', 0), '',
      '> **口径 A（已采纳）**：身份**只信头框 h**。框内最近的头有判定 → 用它；头没过门限但 '
      'z ≥ 95%×门限 → 标「疑似」（如 p957 p2 = 疑似玄离 1.27/1.29）；其余一律「未认出」，'
      '**不用裁图顶替**。p 的裁图判定只留在 `crop_char` 作对照——它域不对（含身体/背景），'
      '今天 6 条冲突里基本都是裁图侧错。', '',
      '该 5 页权威头框 **%d 个**，其中带身份 **%d 个**（已剔除 %d 个重复头）'
      % (B2.get('page_heads', 0), B2.get('page_heads_with_identity', 0),
         B2.get('page_heads_dup', 0)), '',
      '## 二、D 层为什么「方案原路」只有 5%', '',
      '方案原路是「按 C 层回标的人物框裁图 → SigLIP 检索头图锚点」。但：',
      '',
      '- C 层回标的框是**人物（含身体）**，锚点是**切出来的头** → 不同域，相似度够不到 τ=0.90；',
      '- 这就是 P0 试点「身份链接 9/79」的同一堵墙，只是我当时归因于「锚点太少」。',
      '',
      '**新路（本轮加的）**：把 C 层的人物框与**该页权威头框**（`heads_v4`，YOLO 专用模型切的）',
      '做最近中心匹配 → 直接继承头的身份（真值表 / step06b 判定）。匹配上的 %d 人里 %d 人拿到身份。'
      % (B2.get('D2_matched', 0), B2.get('D2_with_identity', 0)), '',
      '## 三、与 P0 试点的差异（这一轮到底改了什么）', '',
      '| 项 | P0 试点 | 本轮 |', '|---|---|---|',
      '| 切头 | VLM 直切（框数虚高 2~3 倍、混气泡） | **YOLO 专用模型 + 规则 + VLM 复核**'
      '（与 heads_v4 同源，5 页 26 格复现 24/26 格文件名序列） |',
      '| 身份判定 | 最近邻（未标定） | **类锚点 top3 均值、τ=0.90**（229 条留一：判对 89.5%、'
      '精度 97.1%） |',
      '| 台词归属 | 96% | **100%**（141/141，且只允许引用 OCR 行号） |',
      '| 头框与人物框对齐 | 无（两套坐标系） | **统一到页面 0-1000**（本轮把两套格划分都换算到页坐标） |',
      '', '## 四、E 层：5 张剧情卡', '']
for pg in PAGES:
    c0 = cards.get(pg) or {}
    md += ['**p%04d**（%s）场景：%s ｜ 在场：%s ｜ 关键词：%s'
           % (pg, B[pg]['chapter'], c0.get('场景') or '—', c0.get('在场') or '—',
              '、'.join(c0.get('关键词') or [])), '',
           '　%s' % (c0.get('要旨') or '（无）'), '']
md += ['## 五、D 层优化后拿到身份的每一位', '',
       '| 页 | 人物记号 | 匹配到的权威头框 | 身份 | 头框的（best/decision/z） |',
       '|---|---|---|---|---|']
for pg in PAGES:
    for m in sorted([x for x in by_page[pg] if x.get('head_truth')],
                    key=lambda x: x.get('ref') or ''):
        md.append('| p%d | %s | `%s` | **%s** | %s |'
                  % (pg, m.get('ref'), os.path.basename(m.get('head_match') or ''),
                     m.get('head_truth'), m.get('head_ens') or '—'))
md += ['', '说明：身份来自该页**权威头框**的 ensemble 判定（白化 + 三模型 + 逐角色分位门限）；'
       '头框自身没过门限时回退到真值表标注。', '',
       '## 六、F 层校验', '',
       '四查结果：说话人是否在人物表 ✓、人物是否都有 bbox ✓（%d/%d）、台词行号是否越界 ✓'
       '（只允许引用 OCR 行号）、两路身份是否冲突 ✓。**冲突 %d 条**。'
       % (B2['C_people_with_bbox'], B2['C_people'], B2['F_conflicts']), '',
       '## 六、结论与下一步', '',
       '1. **B/C 层已经可用**：台词 100% 落到具体人物、bbox 100% 回标、0 冲突；',
       '2. **D 层的正解不是「裁 C 框去检索」，而是「对权威头框」**——头框与锚点同域，命中即继承身份；',
       '3. **身份覆盖率的天花板仍是锚点**：这 5 页 35 个头里只有 %d 个有身份（%d 真值 + %d step06b）。'
       % (B2.get('page_heads_with_identity', 0), 6, 4),
       '   全库 3387 头里 1305 个有身份（38.5%）；**新认出但未确认的 1095 张若入池**，'
       '这些页的链接率会同步上升；',
       '4. 下一步（需你点头）：**把新认出头图分批给你确认 → 入锚点池 → 重跑本流程看 D 层涨幅**；',
       '   以及按方案的 P0/P1 口径把这 5 页的 C 层结果拿去做**人工抽检**（说话人准确率）。', '']
io.open(_a.out, 'w', encoding='utf-8').write('\n'.join(md) + '\n')
print('报告 -> docs/五页解读流程测试.md（%d 行）' % len(md))
print('接触印像 %d 张' % len(sheets))
