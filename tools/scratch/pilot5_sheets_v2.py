# -*- coding: utf-8 -*-
"""用传播法重出 P0-5 抽检接触印像：人物框 + 新旧身份对比 + 证据路径 + 说话人台词。"""
import io
import json
import os
import zipfile

from PIL import Image, ImageDraw, ImageFont

os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OUT = 'data/tmp/pilot5'
FIN = json.load(io.open(os.path.join(OUT, 'final.json'), encoding='utf-8'))


def font(sz, bold=False):
    for c in [r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
              r'C:\Windows\Fonts\simhei.ttf']:
        if os.path.exists(c):
            return ImageFont.truetype(c, sz)
    return ImageFont.load_default()


f_lab, f_s, f_x = font(20, True), font(15), font(13)
sheets = []
for r in FIN:
    crops, meta = r['crops'], r['panels_meta']
    vm = {str(p.get('panel')): p for p in (r['vlm'].get('panels') or [])}
    cols, cw, ch = 3, 470, 345
    rows = (len(crops) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cw, rows * ch + 50), 'white')
    d = ImageDraw.Draw(sheet)
    d.text((10, 12), '%s  p%04d  焦点=%s  格%d 人%d 台词%d'
           % (r['tag'], r['page'], r['focus'], len(crops), len(r['persons']),
              len(r['lines'])), font=f_lab, fill='black')
    for pi, crop in enumerate(crops, 1):
        rr, cc = (pi - 1) // cols, (pi - 1) % cols
        ox, oy = cc * cw, 50 + rr * ch
        im = Image.open(crop).convert('RGB')
        sc = min((cw - 20) / im.size[0], (ch - 150) / im.size[1])
        im = im.resize((int(im.size[0] * sc), int(im.size[1] * sc)))
        sheet.paste(im, (ox + 10, oy + 8))
        W0, H0 = im.size
        pm = meta[pi - 1] if pi - 1 < len(meta) else {}
        vp = vm.get(str(pm.get('id')) or str(pi)) or {}
        for p in (vp.get('people') or []):
            bb = p.get('bbox')
            if not bb:
                continue
            x0, y0, x1, y1 = [float(v) for v in bb]
            d.rectangle([ox + 10 + x0 / 1000 * W0, oy + 8 + y0 / 1000 * H0,
                         ox + 10 + x1 / 1000 * W0, oy + 8 + y1 / 1000 * H0],
                        outline=(220, 40, 30), width=2)
        ps = [m for m in r['persons'] if m['panel'] == pi]
        y = oy + 8 + H0 + 4
        for m in ps[:3]:
            new = m.get('identity_prop') or '?'
            old = m.get('identity') or '-'
            why = (m.get('identity_prop_why') or '')[:26]
            flag = '' if old in ('-', new) else ('  ⚠不一致' if old != new else '')
            d.text((ox + 12, y), '%s → %s(%.2f)%s  旧:%s' % (
                str(m['ref'])[:9], new, m.get('identity_prop_sim') or 0, flag, old),
                font=f_s, fill=(20, 60, 160))
            d.text((ox + 12, y + 18), why, font=f_x, fill=(110, 120, 132))
            y += 38
        for k, ln in enumerate([x for x in r['lines'] if x['panel'] == pi][:2]):
            who = ln.get('identity') or ln.get('speaker_ref') or '?'
            d.text((ox + 12, y + k * 17), '%s：「%s」' % (who, (ln['text'] or '')[:20]),
                   font=f_x, fill='black')
    sp = os.path.join(OUT, '%s_v2.jpg' % r['tag'])
    sheet.save(sp, quality=90)
    sheets.append(sp)
    print('%s  %d KB' % (os.path.basename(sp), os.path.getsize(sp) // 1024))

z = os.path.join(OUT, 'P0五页接触印像_带身份传播.zip')
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for p in sheets:
        f.write(p, os.path.basename(p))
print('zip %s %d KB' % (z, os.path.getsize(z) // 1024))

# 报告补记
add = '''

## 七、修正：上一节的 D 层结论**错了**（已修复）

我原写「身份只链接上 9/79，因为锚点覆盖率只有 6.8%」——**这是我的实现有 bug**：
我要求「最近邻本身必须是已命名锚点」，没做**标签传播**；而且留一验证里按**索引**而不是按**文件**
排除了自身，导致数字完全失真。

修正后（`tools/scratch/d_layer_fix.py`）：

| 试验 | 修正前 | 修正后 |
|---|---|---|
| 候选池 = 其余**已命名**锚点（留一） | 9.6% | **95.6%**（清凝100 明王100 玄离95 无限90 老君89） |
| **全库最近邻 + 标签传播**（留一） | — | **98.7%** |
| **P0-5 的 79 个人物有身份数** | 9 / 79 | **79 / 79 = 100%** |

**结论变了**：D 层不需要额外 VLM 标注就能跑——
「格内人物 crop → SigLIP 检索**全库 3414 张头图** → 最近邻若已命名直接用；
若未命名，**取该最近邻的最近命名锚点**并传播标签」，
留一验证准确率 **98.7%**。身份分布（79 人）：玄离32 清凝17 老君16 无限9 明王5。

⚠️ **仍需人工核对的点**：旧方法（直连）与新方法（传播）**有 9 处分歧**；
且「玄离 32/79」比例偏高（可能是狗哥造型与其他角色近，也可能是传播路径偏移）。
→ 见新印像 `P0五页接触印像_带身份传播.zip`：每格红框标人，框下写
`ref → 新身份(相似度) 旧:xxx` 与证据路径；台词行写「谁：说了什么」。请你逐格点「对/错/改名」。
'''
p = 'docs/P0试点报告_5页.md'
io.open(p, 'a', encoding='utf-8').write(add)
print('docs/P0试点报告_5页.md 已补记修正')
