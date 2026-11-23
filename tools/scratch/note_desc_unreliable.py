# -*- coding: utf-8 -*-
"""记录：VLM 描述会不准，归属一律以用户判断为准（用户 2026-11-23 明确指出）。"""
import io

F = r'D:\Project\AI_comic_reader\docs\FINDINGS.md'
s = io.open(F, encoding='utf-8').read()
add = """
---

## 用户明确指出：VLM 描述会不准，归属以用户判断为准（2026-11-23）

用户原话：「**0964-4-3 是老君，文字出来的描述有时候不准确**」。

这解释了本文件里多处矛盾的根源 —— `heads_full.jsonl` 的 desc 是模型生成的，
**既可能漏掉关键特征，也可能写错**（例如把老君的额带写成白带、把头饰漏掉）。
所以：

- **凡文字描述与用户判断冲突时，一律以用户判断为准**，不许拿描述去质疑用户标注；
- 不可以用描述去反推归属（本文件的「描述层画像」实验已证明会误判）；
- 描述只适合做「大致分类的参考」（唯一例外是玄离的尖耳/红绳/紫瞳组合）。

`0964_4_3` = 老君 这一条维持不变，真值表不动。

**更正我之前的做法**：我曾因为「同格两张描述都写白带」而请用户复核 `0964_4_1/0964_4_3`，
这是把不可靠的描述当成了证据 —— 以后遇到类似情况应当默认用户标注正确。
"""
if '用户明确指出：VLM 描述会不准' not in s:
    io.open(F, 'w', encoding='utf-8').write(s.rstrip() + '\n' + add)
    print('FINDINGS.md 已记录')

M = r'C:\Users\curre\.copaw\workspaces\J6c4mu\MEMORY.md'
s = io.open(M, encoding='utf-8').read()
old = ('- **本机模型当前无法看图**（多模态被剥离），涉及图像的判断要交给用户。')
new = ('- **本机模型当前无法看图**（多模态被剥离），涉及图像的判断要交给用户。\n'
       '- **VLM 描述（heads_full.jsonl 的 desc）会不准**（漏特征/写错额带颜色）：'
       '与用户标注冲突时**一律以用户为准**，不许拿描述质疑用户；也不要用描述反推归属。')
if old in s and 'VLM 描述（heads_full.jsonl 的 desc）会不准' not in s:
    io.open(M, 'w', encoding='utf-8').write(s.replace(old, new))
    print('MEMORY.md 已记录')
else:
    print('MEMORY.md 跳过（已存在或未匹配）')
