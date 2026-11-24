# -*- coding: utf-8 -*-
"""把 make_final_plan.py 里的「视觉特征」文案换成标签证据（撤回未经验证的外貌描述）。"""
import io

p = r'D:\Project\AI_comic_reader\tools\util\make_final_plan.py'
s = io.open(p, encoding='utf-8').read()
old = """TRAIT = {
    '清凝': '深色短发（波波头）+ 青绿眼 + 绿色发带/头绳',
    '老君': '长深蓝发 + **额头黑绑带** + 蓝灰眼',
    '无限': '长直深蓝发 + 蓝/青绿眼 + **无额带**（额头干净）',
    '玄离': '深蓝黑发 + **紫罗兰眼** + **尖耳**（精灵耳）',
}"""
new = """# 以 Danbooru 标签后验为准（数值来源），不用未经验证的外貌描述
TRAIT = {
    '清凝': 'black_hair 0.76（他人 ≤0.23）+ hair_ribbon',
    '老君': 'headband 0.46（他人 ≤0.07）+ brown_hair/eyes',
    '无限': 'yellow_eyes 0.44（老君 0.005）+ brown_eyes 0.65',
    '玄离': 'purple_eyes 0.17（他人 ≤0.004）+ fangs / red_eyes',
}"""
assert old in s, 'TRAIT 块没匹配上'
s = s.replace(old, new)
s = s.replace('视觉特征：%s', '标签证据：%s')
s = s.replace('| **清凝** | %s | 少女 |', '| **清凝** | %s | 标签统计 |')
s = s.replace('| **老君** | %s | 长发 |', '| **老君** | %s | 标签统计 |')
s = s.replace('| **无限** | %s | 长发 |', '| **无限** | %s | 标签统计 |')
s = s.replace('| **玄离** | %s | 尖耳 |', '| **玄离** | %s | 标签统计 |')
# 把那段「更正」提示改成撤回说明（用「」避免引号冲突）
marker = '> ⚠️ **更正**：我上一轮说'
i = s.find(marker)
if i > 0:
    j = s.find("A('", i)
    k = s.find("')", j)
    s = s[:i] + ('> ⚠️ 上表原先是我【看图】写的外貌描述 —— 但**我看不到图**'
                 '（见 更正_撤回看图结论），那些描述已撤回；本表改为**标签后验统计**。\n'
                 "' )" ) + s[k + 2:]
io.open(p, 'w', encoding='utf-8').write(s)
print('patched make_final_plan.py')
