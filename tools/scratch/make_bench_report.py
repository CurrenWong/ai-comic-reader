# -*- coding: utf-8 -*-
"""生成判别人物方法的对比报告（HTML，含内联 SVG 图），随后由 html2png.py 转 PNG。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
D = json.load(io.open('data/tmp/bench_cross.json', encoding='utf-8'))
S, ACC, DIST = D['summary'], D['acc5'], D['dist']
CH = ['清凝', '老君', '无限', '玄离', '明王']
ORDER = ['M2 top3（现行）', 'M1 最近锚点', 'M3 top10', 'M4 z_neg', 'M6 三模型集成',
         'M5 白化+top3', 'M7 白化+三模型集成']
SHORT = {'M2 top3（现行）': 'top3（现行）', 'M1 最近锚点': '最近锚点', 'M3 top10': 'top10',
         'M4 z_neg': 'z_neg 标准化', 'M6 三模型集成': '三模型集成',
         'M5 白化+top3': '白化+top3', 'M7 白化+三模型集成': '白化+集成'}


def esc(s):
    return str(s)


# ---------- SVG 工具 ----------
def svg_bars(rows, w=980, h=300, title=''):
    """rows = [(标签, 值 0-1)] 横向条形。"""
    n = len(rows)
    bh = 30
    top = 34
    out = ['<svg width="%d" height="%d" viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">'
           % (w, top + n * bh + 16, w, top + n * bh + 16)]
    out.append('<text x="0" y="18" font-size="15" font-weight="bold">%s</text>' % title)
    for i, (lab, v) in enumerate(rows):
        y = top + i * bh
        bw = int(560 * max(0, min(1, v)))
        col = '#1e6fd9' if v >= 0.96 else ('#0f9d58' if v >= 0.93 else '#d93025')
        out.append('<text x="0" y="%d" font-size="13">%s</text>' % (y + 18, lab))
        out.append('<rect x="170" y="%d" width="%d" height="18" fill="%s" rx="3"/>'
                   % (y + 4, bw, col))
        out.append('<text x="%d" y="%d" font-size="13" fill="#333">%.3f</text>'
                   % (170 + bw + 8, y + 18, v))
    out.append('</svg>')
    return '\n'.join(out)


def svg_grouped(per_char, methods, w=980, h=300, title=''):
    """per_char[c][m] = AUC；按角色分组，每组一条 = 一个方法。"""
    n = len(CH)
    gw = w / n
    out = ['<svg width="%d" height="%d" viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">'
           % (w, h, w, h)]
    out.append('<text x="0" y="18" font-size="15" font-weight="bold">%s</text>' % title)
    cols = ['#9aa0a6', '#1e6fd9', '#0f9d58']
    base, top, bh = h - 34, 34, 22
    for gi, c in enumerate(CH):
        x0 = gi * gw + 18
        out.append('<text x="%.0f" y="%d" font-size="13" font-weight="bold">%s</text>'
                   % (x0, h - 12, c))
        for mi, m in enumerate(methods):
            v = per_char[c][m]
            bh2 = int((base - top) * max(0, min(1, v)))
            x = x0 + mi * (bh + 6)
            out.append('<rect x="%.0f" y="%d" width="%d" height="%d" fill="%s" rx="2"/>'
                       % (x, base - bh2, bh, bh2, cols[mi % len(cols)]))
            out.append('<text x="%.0f" y="%d" font-size="10" fill="#333">%.2f</text>'
                       % (x - 2, base - bh2 - 3, v))
    for mi, m in enumerate(methods):
        out.append('<rect x="%d" y="26" width="12" height="12" fill="%s"/>'
                   % (400 + mi * 130, cols[mi % len(cols)]))
        out.append('<text x="%d" y="36" font-size="12">%s</text>'
                   % (416 + mi * 130, SHORT.get(m, m)))
    out.append('</svg>')
    return '\n'.join(out)


def svg_hist(pos, neg, w=440, h=210, title='', bins=24):
    """两条叠加直方图（正=蓝、负=红）。"""
    allv = list(pos) + list(neg)
    if not allv:
        return ''
    lo, hi = min(allv), max(allv)
    span = (hi - lo) or 1
    ph = [0] * bins
    nh = [0] * bins
    for v in pos:
        ph[min(bins - 1, int((v - lo) / span * bins))] += 1
    for v in neg:
        nh[min(bins - 1, int((v - lo) / span * bins))] += 1
    mx = max(max(ph), max(nh)) or 1
    out = ['<svg width="%d" height="%d" viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">'
           % (w, h, w, h)]
    out.append('<text x="0" y="14" font-size="13" font-weight="bold">%s</text>' % title)
    bw = (w - 50) / bins
    for i in range(bins):
        x = 40 + i * bw
        h1 = int((h - 60) * ph[i] / mx)
        h2 = int((h - 60) * nh[i] / mx)
        out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="#1e6fd9" opacity="0.75"/>'
                   % (x, h - 30 - h1, bw - 1, h1))
        out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="#d93025" opacity="0.45"/>'
                   % (x, h - 30 - h2, bw - 1, h2))
    out.append('<line x1="40" y1="%d" x2="%d" y2="%d" stroke="#888"/>'
               % (h - 30, w - 6, h - 30))
    out.append('<text x="0" y="%d" font-size="11">%.2f</text>' % (h - 30, lo))
    out.append('<text x="%d" y="%d" font-size="11">%.2f</text>' % (w - 44, h - 30, hi))
    out.append('<text x="0" y="%d" font-size="12">蓝=该角色正样本 ｜ 红=其余四人负样本</text>'
               % (h - 8))
    out.append('</svg>')
    return '\n'.join(out)


# ---------- 组装 HTML ----------
macro = [(SHORT.get(m, m), S[m]['_宏平均']['auc']) for m in ORDER]
per_char = {c: {m: S[m][c]['auc'] for m in ORDER} for c in CH}
worst = ['无限', '老君', '玄离']

rows = ['<table><tr><th>方法</th><th>宏平均 AUC</th>'
        + ''.join('<th>%s</th>' % c for c in CH)
        + '<th>五选一准确率</th><th>说明</th></tr>']
NOTE = {'M1 最近锚点': '单个最像的锚点，易受极端样本影响',
        'M2 top3（现行）': '现行 step06b 用这个（τ=0.90 原始相似度）',
        'M3 top10': '更平滑但把噪声锚点也算进来',
        'M4 z_neg': '按该类负样本分布标准化（只换尺子，不换特征）',
        'M5 白化+top3': '<b>头图库上 PCA 白化（256 维）后再算</b>',
        'M6 三模型集成': 'SigLIP+CLIP+DINOv2 各自标准化后平均',
        'M7 白化+三模型集成': '<b>白化 + 三模型集成（本轮最优）</b>'}
for m in ORDER:
    st = S[m]['_宏平均']['auc']
    cls = ' class="best"' if st >= 0.97 else (' class="worst"' if st < 0.94 else '')
    rows.append('<tr%s><td>%s</td><td><b>%.3f</b></td>%s<td>%s</td><td>%s</td></tr>'
                % (cls, SHORT.get(m, m), st,
                   ''.join('<td>%.3f</td>' % S[m][c]['auc'] for c in CH),
                   ('%.1f%%' % (100 * ACC[m]) if m in ACC else '—'), NOTE[m]))
rows.append('</table>')

hists = []
for c in worst:
    p2 = DIST['M2 top3（现行）'][c]['pos']
    n2 = DIST['M2 top3（现行）'][c]['neg']
    p5 = DIST['M5 白化+top3'][c]['pos']
    n5 = DIST['M5 白化+top3'][c]['neg']
    hists.append('<div class="pair"><div class="col">%s</div><div class="col">%s</div></div>'
                 % (svg_hist(p2, n2, title='%s · 现行 top3（AUC %.3f）'
                             % (c, S['M2 top3（现行）'][c]['auc'])),
                    svg_hist(p5, n5, title='%s · 白化+top3（AUC %.3f）'
                             % (c, S['M5 白化+top3'][c]['auc']))))

op_rows = ['<table><tr><th>角色</th><th>M7 AUC</th><th>FPR=5% 时的召回</th>'
           '<th>正样本 p5 / p95</th><th>负样本 p95</th></tr>']
for c in CH:
    s7 = S['M7 白化+三模型集成'][c]
    s5 = S['M5 白化+top3'][c]
    op_rows.append('<tr><td>%s</td><td>%.3f</td><td><b>%.0f%%</b></td><td>%.2f / %.2f</td>'
                   '<td>%.2f</td></tr>'
                   % (c, s7['auc'], 100 * s5['rec5'], s5['pos_p5'], s5['pos_p95'],
                      s5['neg_p95']))
op_rows.append('</table>')

html = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>判别人物方法对比 · 真值表内部交叉反例基准</title>
<style>
 body{{font-family:"Microsoft YaHei","Segoe UI",sans-serif;color:#202124;margin:0;padding:28px 34px;width:1060px;background:#fff}}
 h1{{font-size:25px;margin:0 0 6px}} h2{{font-size:18px;margin:26px 0 8px;border-left:5px solid #1e6fd9;padding-left:10px}}
 h3{{font-size:15px;margin:16px 0 6px}}
 .sub{{color:#5f6368;font-size:13px;margin-bottom:14px;line-height:1.6}}
 .key{{background:#eef4ff;border:1px solid #c9dcff;border-radius:8px;padding:12px 14px;font-size:14px;line-height:1.7}}
 table{{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}}
 th,td{{border:1px solid #dcdfe4;padding:6px 8px;text-align:center}}
 th{{background:#f4f6f8;font-weight:600}}
 tr.best td{{background:#e8f7ee}} tr.worst td{{background:#fdecea}}
 .pair{{display:flex;gap:8px}} .col{{flex:1}}
 ul{{font-size:13.5px;line-height:1.85;margin:6px 0 6px 6px}}
 code{{background:#f4f6f8;padding:1px 5px;border-radius:4px;font-size:12.5px}}
 .foot{{color:#80868b;font-size:12px;margin-top:22px;border-top:1px solid #e8eaed;padding-top:10px}}
</style></head><body>
<h1>判别人物方法对比 —— 真值表内部交叉反例基准</h1>
<div class="sub">
 数据：<code>data/truth_final.json</code> 236 个锚点（清凝 89 · 老君 47 · 无限 47 · 玄离 23 · 明王 30）｜
 嵌入：SigLIP-B/16-224 · CLIP ViT-B/32 · DINOv2-small（头图库 3419 张上自算）<br>
 基准设计：<b>评某个角色时，其余四人的锚点就是负样本</b>；正样本用留一（排除自身）。
 AUC 是阈值无关的分离度；「FPR=5% 时的召回」= 允许 5% 的负样本越过门限时能捞回多少自己人。
</div>

<div class="key">
<b>一句话结论：</b>现行 <code>top3 均值 + 原始相似度门限</code> 的类间分离度只有 <b>宏平均 AUC 0.932</b>，
其中 <b>无限 0.849 / 玄离 0.850 / 老君 0.906</b> 与其它角色大面积重叠（重叠带 0.69–0.76）——
这就是"门限怎么调都不稳、换个角色就崩"的根源。<br>
<b>在头图库上做 PCA 白化后重算，宏平均 AUC 立刻升到 0.970</b>（无限 0.849→<b>0.949</b>、
玄离 0.850→<b>0.920</b>、老君 0.906→<b>0.947</b>）；再加三模型集成到 <b>0.976</b>。
白化只是换了一把"尺子"（768 维 → 256 维、去公共方向），不引入任何外部数据、不花钱。
</div>

<h2>一、七种方法对比</h2>
{rows}
<div class="sub">五选一准确率（在已知"必是五人之一"时 argmax）现行已有 <b>94.1%</b>，
说明"分五个人"这件事不难；<b>难的是"是不是这五个人"</b>——那要看 AUC 与重叠带。</div>

<h2>二、宏平均 AUC 排名</h2>
{bars}

<h2>三、逐角色 AUC：现行 vs 白化 vs 白化+集成</h2>
{grouped}

<h2>四、分数分布：正样本 vs 负样本（最差的三位）</h2>
{hists}
<div class="sub">蓝=该角色自己的分数分布，红=其余四人对该评分函数的分数分布。
左列是现行方法，右列是加白化后。红蓝分离得越开，门限就越稳。</div>

<h2>五、建议操作点（白化 + 三模型集成）</h2>
{ops}
<div class="sub">「FPR=5% 时的召回」用白化+top3 的值（M7 的 AUC 更高，但门限口径需按白化分布重新标定）。
含义：允许 5% 的他人头像越过门限时，能认出自己人 <b>74%–100%</b>。
注意 <b>老君这一格是 74%，比现行的 79% 略低</b>——它的 AUC 从 0.906 升到 0.947，
说明白化后"分数分布形状"变了，<b>门限必须按白化分布重标（这一步尚未做）</b>。</div>

<h2>六、局限（诚实交代）</h2>
<ul>
<li><b>反例只含其余四人</b>，不含配角/路人。"是不是五人之外的角色"这件事本基准<b>测不了</b>——
 需要另一套外部反例（我已探过：<code>pages.vlm.jsonl</code> 里另有 22 个具名角色可做，但可稳定落地的格只有 20 个，
 需要先在他们的格上补切头图才能扩样）。</li>
<li><b>锚点数不平衡</b>（清凝 89 vs 玄离 23）——少数类 AUC 方差更大。</li>
<li>锚点标签来自真值表（用户指认 / 逐张判定），<b>不是独立第三方标注</b>；标错会同时污染正负两侧。</li>
<li>白化矩阵在<b>同一批头图库</b>上拟合，属于"同域拟合"；换一本书需要重拟（成本：一次 SVD，秒级）。</li>
<li>清凝偏高（0.98）可能因她造型统一；无限/玄离偏低与"老君↔无限撞脸"的既有结论一致。</li>
</ul>

<h2>七、下一步（建议）</h2>
<ul>
<li><b>把白化接进正式判别</b>：<code>tools/pipeline/step06b_head_identity.py</code> 增加 <code>--scorer whiten|top3|ensemble</code>，
  <b>默认先不变</b>，用同一基准回归对比后再切默认值；</li>
<li><b>把本基准固化成常设回归测试</b>：每次改判别方法/加锚点后跑一次，看宏平均 AUC 与逐角色 AUC 是否退化；</li>
<li>用<b>白化分数</b>重标定门限（现在 τ=0.90 是原始相似度口径，白化后要按白化分布的 p5/p95 重新定）；</li>
<li>可选：把 <code>--scorer</code> 的结果与"新认出头图确认包"联动，<b>只把高置信（白化后 FPR=5% 以上）的新认出头图送去确认</b>，
  减少你要看的张数。</li>
</ul>

<div class="foot">生成：2026-11-26 ｜ 脚本 <code>tools/scratch/bench_cross.py</code> ｜
数据 <code>data/tmp/bench_cross.json</code> ｜ 全部数字可在本地复跑（零 API 调用）</div>
</body></html>""".format(
    rows='\n'.join(rows),
    bars=svg_bars(macro, title='宏平均 AUC（越高越能分开"自己人"与"其他角色"）'),
    grouped=svg_grouped(per_char, ['M2 top3（现行）', 'M5 白化+top3', 'M7 白化+三模型集成'],
                        title='逐角色 AUC：灰=现行 · 蓝=白化 · 绿=白化+集成'),
    hists='\n'.join(hists),
    ops='\n'.join(op_rows))
os.makedirs('docs/png', exist_ok=True)
p = 'docs/人物判别方法对比.html'
io.open(p, 'w', encoding='utf-8').write(html)
print('HTML -> %s（%d KB）' % (p, len(html) // 1024))
