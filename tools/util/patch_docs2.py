# -*- coding: utf-8 -*-
"""补充文档：核对页用法 + 人头黑边问题。"""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# REPO.md: 工具表补三行
p = os.path.join(ROOT, 'docs', 'REPO.md')
s = io.open(p, encoding='utf-8').read()
anchor = '| `build_profiles.py` / `check_profiles.py` |'
row = ('| `build_viewer.py` | 生成 `chars/人物核对.html`（看/改描述、剔除错图、导出修正） |\n'
       '| `apply_corrections.py` | 把核对页导出的 `修正.json` 写回 `user_names.json` / `person_desc_edits.json` |\n'
       '| `head_bbox.py` | 计算人头裁图的去黑边内容框，缓存到 `data/head_bbox.json` |\n')
if 'build_viewer.py' not in s:
    s = s.replace(anchor, row + anchor, 1)
io.open(p, 'w', encoding='utf-8').write(s)
print('REPO.md ok')

# FINDINGS.md: 追加一条
q = os.path.join(ROOT, 'docs', 'FINDINGS.md')
if os.path.exists(q):
    t = io.open(q, encoding='utf-8').read()
    if '人头裁图带大片纯黑' not in t:
        t += ('\n## 人头裁图带大片纯黑（2026-11-22 发现）\n\n'
              '抽查 `chars/heads/` 的 4 张：`p0146_5_2` 45%、`p0023_3_2` 58%、'
              '`p0033_2_7` 77% 的像素是纯黑（<18）。即裁出来的「人头」里大部分是黑块，'
              '人脸只占一侧。\n\n'
              '影响：三票比对时模型看到的有效像素很少，判断主要靠侧脸轮廓，'
              '这也是「同一人被拆成多簇」的可能原因之一。\n\n'
              '临时对策：核对页用 `data/head_bbox.json` 把黑边裁掉显示，人眼核对不受影响。\n\n'
              '根治：`step06_heads` 的 bbox 从 panel 坐标映射到页面坐标时比例不对'
              '（crop 宽高比接近 1.8，正常人头应接近 0.75）。需要修映射后重跑切头。\n')
        io.open(q, 'w', encoding='utf-8').write(t)
        print('FINDINGS.md 已追加')
    else:
        print('FINDINGS.md 已有该条')
