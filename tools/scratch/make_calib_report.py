# -*- coding: utf-8 -*-
"""白化口径的门限标定报告（HTML → PNG）。"""
import io
import json
import os

os.chdir(r'D:\Project\AI_comic_reader')
D = json.load(io.open('data/tmp/calib_whiten.json', encoding='utf-8'))
CH = ['清凝', '老君', '无限', '玄离', '明王']
per = D['per']
THR = D['thr']

rows = ['<table><tr><th>角色</th><th>锚点数</th><th>认出（召回）</th><th>没过门限→未知</th>'
        '<th>被其他角色抢走</th><th>误收他人</th></tr>']
for c in CH:
    p = per[c]
    rc = 100 * p['tp'] / max(1, p['n'])
    cls = ' class="bad"' if rc < 85 else ''
    rows.append('<tr%s><td>%s</td><td>%d</td><td><b>%d（%.0f%%）</b></td><td>%d</td>'
                '<td>%d</td><td>%d</td></tr>'
                % (cls, c, p['n'], p['tp'], rc, p['miss'], p['stolen'], p['fp']))
rows.append('<tr class="sum"><td>合计</td><td>%d</td><td><b>%d（%.1f%%）</b></td>'
            '<td colspan="3">其余走「未知」，不再硬塞给某个角色</td></tr>'
            % (D['n'], D['tot'], 100 * D['tot'] / D['n']))
rows.append('</table>')

thr_rows = ['<table><tr><th>角色</th>%s</tr>' % ''.join('<th>%s</th>' % c for c in CH),
            '<tr><td>白化集成 z 门限（FPR=5%%）</td>%s</tr>'
            % ''.join('<td><b>%.2f</b></td>' % THR[c] for c in CH), '</table>']

hard = [('0875_4_1.jpg', '清凝', '老君 0.897 ✗', '清凝 +2.15 ✓', 'ok'),
        ('0875_5_1.jpg', '玄离', '无限 0.872 ✗', '无限 +0.08 ✗', 'bad'),
        ('0875_3_1.jpg', '玄离', '玄离 0.948 ✓', '玄离 +6.29 ✓', 'ok')]
hrows = ['<table><tr><th>头图</th><th>真值</th><th>现行 top3</th><th>白化 + 集成</th>'
         '<th>结论</th></tr>']
for f, t, a, b, k in hard:
    hrows.append('<tr class="%s"><td><code>%s</code></td><td>%s</td><td>%s</td><td>%s</td>'
                 '<td>%s</td></tr>'
                 % ('ok' if k == 'ok' else 'bad', f, t, a, b,
                    '白化修好了' if k == 'ok' and '✗' in a else ('一致' if k == 'ok' else
                                                                '仍未修好')))
hrows.append('</table>')

html = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>白化口径的门限标定</title><style>
 body{{font-family:"Microsoft YaHei",sans-serif;color:#202124;margin:0;padding:26px 32px;width:1040px;background:#fff}}
 h1{{font-size:24px;margin:0 0 4px}} h2{{font-size:17px;margin:22px 0 8px;border-left:5px solid #1e6fd9;padding-left:10px}}
 .sub{{color:#5f6368;font-size:13px;line-height:1.65;margin-bottom:10px}}
 .key{{background:#eef4ff;border:1px solid #c9dcff;border-radius:8px;padding:12px 14px;font-size:13.5px;line-height:1.75}}
 table{{border-collapse:collapse;width:100%;font-size:13px;margin:6px 0}}
 th,td{{border:1px solid #dcdfe4;padding:6px 8px;text-align:center}}
 th{{background:#f4f6f8}} tr.bad td{{background:#fdecea}} tr.ok td{{background:#e8f7ee}}
 tr.sum td{{background:#f4f6f8;font-weight:600}}
 code{{background:#f4f6f8;padding:1px 5px;border-radius:4px;font-size:12px}}
 ul{{font-size:13px;line-height:1.8}} .foot{{color:#80868b;font-size:12px;margin-top:18px;border-top:1px solid #e8eaed;padding-top:8px}}
</style></head><body>
<h1>白化口径的门限标定（承接《判别人物方法对比》）</h1>
<div class="sub">口径：头图库 PCA 白化（256 维）+ SigLIP/CLIP/DINOv2 三模型 z 平均；
门限按每个角色「其余四人」的 z 分布 <b>FPR=5% 分位</b> 定；正样本留一。
参与标定锚点 <b>{n}</b> / 236（4 张参考图不在 CLIP/DINOv2 缓存，已跳过）。</div>

<div class="key">
<b>结论：</b>把门限从「原始相似度 0.90」换成「白化 z 的逐角色分位」后，
锚点认对率 <b>{acc}%</b>，<b>其余走「未知」而不是硬塞</b>——
这正是"泛化"要的行为。未标注头图的判出量从现行的 1108 张降到约 <b>{ex}</b> 张，
而且不再挤在 0.90–0.935 那个脆弱带里。<br>
<b>最有说服力的一例：</b>你上次指出的 <code>0875_4_1</code>（真值清凝），
现行口径判成「老君」，<b>白化后判回「清凝」</b>。
</div>

<h2>一、门限</h2>
{thr}
<h2>二、该操作点上的表现</h2>
{rows}
<h2>三、已知难点复核（真人指认过的三张）</h2>
{hrows}
<div class="sub">诚实记录：<code>0875_5_1</code>（你指认=玄离，页底补切那张）<b>白化后仍判错</b>——
它是个大特写侧脸，落在老君/无限/玄离这条老混淆带上。单张全脸特写在 256 维白化空间里仍然不够分。</div>

<h2>四、对"你要确认多少张"的影响</h2>
<table><tr><th>口径</th><th>未标注头图判出量</th><th>分布特征</th></tr>
<tr><td>现行：原始 top3 τ=0.90</td><td><b>1108</b> 张</td>
<td>其中 <b>1024 张挤在 0.90–0.935 脆弱带</b>（最难保证对）</td></tr>
<tr class="ok"><td>白化 + 逐角色分位门限</td><td><b>约 {ex} 张</b>（抽样 300 外推）</td>
<td>多角色争抢仅 {amb} / {sample} 张；分项 {byc}</td></tr></table>
<div class="sub">含义：需要你人工确认的量下降约 20%，且剩下的更"该确认"。</div>

<h2>五、落地建议（默认不改，先可切换）</h2>
<ul>
<li>在 <code>tools/pipeline/step06b_head_identity.py</code> 增加 <code>--scorer whiten|top3|ensemble</code>
 与 <code>--thr-mode quantile</code>（逐角色分位），<b>默认保持现行</b>，用同一基准回归后再切；</li>
<li>把这套标定固化成<b>常设回归测试</b>：改判别方法/加锚点后重跑，看逐角色召回与门限是否漂移；</li>
<li>你在看的那 30 张（非五人候选）确认后，把「未知角色」当第 6 类重跑基准——
  <b>那时才能量出 870 张里的误报率</b>（现在没有负样本标签，测不了）。</li>
</ul>

<h2>六、局限</h2>
<ul>
<li>玄离召回最低（78%）：它锚点最少（23）且有 5 张没过门限——门限对少数类是保守的；</li>
<li><code>0875_5_1</code> 仍判错，说明大特写侧脸的泛化仍是缺口；</li>
<li>白化矩阵在同一头图库上拟合（同域），换书需重拟（一次 SVD，秒级）；</li>
<li>4 张上传参考图未参与（不在 CLIP/DINOv2 缓存）；补算后可重跑。</li>
</ul>
<div class="foot">2026-11-26 ｜ 脚本 <code>tools/scratch/calib_whiten_op2.py</code> ｜
数据 <code>data/tmp/calib_whiten.json</code> ｜ 全本地计算，零 API 调用</div>
</body></html>""".format(n=D['n'], acc='%.1f' % (100 * D['tot'] / D['n']), ex=D['extrapolated'],
                         thr='\n'.join(thr_rows), rows='\n'.join(rows),
                         hrows='\n'.join(hrows), amb=D['ambiguous'], sample=D['sample'],
                         byc=json.dumps(D['by_char'], ensure_ascii=False))
p = 'docs/门限标定_白化口径.html'
io.open(p, 'w', encoding='utf-8').write(html)
print('HTML -> %s' % p)
