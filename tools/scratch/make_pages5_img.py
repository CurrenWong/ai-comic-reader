# -*- coding: utf-8 -*-
"""① 把 6 张角色画廊拼成一张长图 ② 出「出场页清单」HTML 报告（供转 PNG）。"""
import io
import json
import os

from PIL import Image, ImageDraw, ImageFont

os.chdir(r'D:\Project\AI_comic_reader')
OUT = 'data/tmp/gallery5'
D = json.load(io.open('data/tmp/pages5.json', encoding='utf-8'))
CH = ['清凝', '老君', '无限', '玄离', '明王', '未知角色']


def font(sz, bold=False):
    for p in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc']:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


# ---------- ① 拼接 ----------
ims = [Image.open(os.path.join(OUT, '%s.jpg' % c)) for c in CH
       if os.path.exists(os.path.join(OUT, '%s.jpg' % c))]
W = max(i.size[0] for i in ims)
gap = 10
H = sum(i.size[1] + gap for i in ims) + 40
sheet = Image.new('RGB', (W, H), (245, 246, 248))
d = ImageDraw.Draw(sheet)
d.text((10, 8), '模型新认出头图画廊（未经确认，仅候选）', font=font(22, True), fill='black')
y = 40
for im in ims:
    sheet.paste(im, (0, y))
    y += im.size[1] + gap
p = os.path.join(OUT, '五人+未知_新认出头图画廊.jpg')
sheet.save(p, quality=84)
print('画廊 -> %s %s %d KB' % (p, sheet.size, os.path.getsize(p) // 1024))

# ---------- ② HTML ----------
rows = ['<table><tr><th>角色</th><th>已确认页</th><th>模型新增页</th><th>合计页</th>'
        '<th>模型新认出头数</th></tr>']
tot_conf = tot_new = 0
for c in CH:
    nc = len([x for x in D['conf'][c]])
    nm = len(set(D['model'][c]) - set(D['conf'][c]))
    tot_conf += nc
    tot_new += nm
    cls = ' class="warn"' if c == '未知角色' else ''
    rows.append('<tr%s><td>%s</td><td>%d</td><td>%d</td><td><b>%d</b></td><td>%d</td></tr>'
                % (cls, c, nc, nm, len(set(D['conf'][c]) | set(D['model'][c])),
                   len([h for h in D['model'][c]])))
rows.append('<tr class="sum"><td>合计（去重前）</td><td>%d</td><td>%d</td><td>—</td>'
            '<td>—</td></tr></table>' % (tot_conf, tot_new))
corows = ['<table><tr><th>角色对</th><th>共享页数</th></tr>']
for k, v in sorted(D['co'].items(), key=lambda t: -t[1])[:12]:
    corows.append('<tr><td>%s</td><td>%d</td></tr>' % (k, v))
corows.append('</table>')

html = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>五人出场页清单（ensemble 口径）</title><style>
 body{{font-family:"Microsoft YaHei",sans-serif;color:#202124;margin:0;padding:26px 32px;width:1040px}}
 h1{{font-size:24px;margin:0 0 6px}} h2{{font-size:17px;margin:22px 0 8px;border-left:5px solid #1e6fd9;padding-left:10px}}
 .sub{{color:#5f6368;font-size:13px;line-height:1.7;margin-bottom:10px}}
 .key{{background:#eef4ff;border:1px solid #c9dcff;border-radius:8px;padding:12px 14px;font-size:13.5px;line-height:1.75}}
 .warnbox{{background:#fdecea;border:1px solid #f5c2bd;border-radius:8px;padding:12px 14px;font-size:13.5px;line-height:1.75;margin-top:10px}}
 table{{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}}
 th,td{{border:1px solid #dcdfe4;padding:6px 8px;text-align:center}}
 th{{background:#f4f6f8}} tr.warn td{{background:#fdecea;font-weight:600}}
 tr.sum td{{background:#f4f6f8;font-weight:600}}
 code{{background:#f4f6f8;padding:1px 5px;border-radius:4px;font-size:12px}}
 ul{{font-size:13px;line-height:1.85}} .foot{{color:#80868b;font-size:12px;margin-top:18px;border-top:1px solid #e8eaed;padding-top:8px}}
</style></head><body>
<h1>五人出场页清单 · 同框关系（ensemble 口径，全库）</h1>
<div class="sub">来源：<code>data/tmp/id_ens.jsonl</code>（白化+三模型+逐角色分位门限，3388 头）
＋ 真值表已确认条目。<b>「模型新增页」未经你确认，仅作候选。</b></div>
<div class="key"><b>怎么读：</b>"合计页"=该角色出现在多少页；"模型新增页"=当前锚点之外、模型认为还有它出现的页数。
这是解读要用的原料（谁在哪几页、谁和谁同框），不是最终结论。</div>
<h2>一、出场页</h2>
{rows}
<h2>二、同框（共享页数 top12）</h2>
{corows}
<h2>三、必须说的风险</h2>
<div class="warnbox"><b>「未知角色」这一类的性质与其它五类不同：</b>它内部并不是同一个人
（是青丘 / 山新 / 罗小白 / 阿根 等不同角色的合集），所以它更像一个"拒绝类"而不是"某一类"。
现在它由 9 张确认样本撑起，却认领了 <b>274 个头 / 217 页</b> —— 数量明显偏大，
<b>必须先用你确认的一批样本核实它的精度</b>，否则它会吞掉本该属于未知/配角的头。<br>
建议：把「未知角色」拆成按角色命名的桶（青丘、山新、罗小白、阿根…），或把它降级为
"不入判定的拒绝集"（只在其余五类都没过门限时用来兜底）。</div>
<h2>四、下一步（等你）</h2>
<ul>
<li>这批页清单要不要按章整理成"逐章出场表"（解读文章里能直接用）；</li>
<li>「未知角色」拆分/降级，二选一；</li>
<li>#8 与 B 组其余 15 张的确认含义；默认是否切 <code>ensemble</code>；</li>
<li>画廊（另发一张长图）里若有你一眼认出是五人的，告诉我编号即可入表。</li>
</ul>
<div class="foot">2026-11-26 ｜ 脚本 <code>tools/scratch/make_pages5.py</code>、
<code>make_pages5_img.py</code> ｜ 数据 <code>data/tmp/pages5.json</code> ｜ 全本地，零 API</div>
</body></html>""".format(rows='\n'.join(rows), corows='\n'.join(corows))
io.open('docs/五人出场页清单.html', 'w', encoding='utf-8').write(html)
print('HTML -> docs/五人出场页清单.html')
