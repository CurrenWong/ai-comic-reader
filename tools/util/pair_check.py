# -*- coding: utf-8 -*-
"""核对具体两个头是不是同一人（可指定文件），带多票与理由。"""
import json
import os
import re
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

import vlm  # noqa: E402

PROMPT = """第 1 张与第 2 张都是同一部漫画里的人物头部特写。

判断是不是同一个人。只输出 JSON：
{"same": true/false, "conf": 0.0, "basis": "发型/发色/耳饰/发带等具体差异或一致点"}

注意：同一作品里可能有"深蓝长发+发带"这类高度相似的角色，
请重点看**耳饰形状（大圆环 vs 水滴/长条）、发带有无花纹、分缝位置、鬓角走向**。"""


def main():
    pairs = [('chars/heads/p0066_1_1.jpg', 'chars/heads/p0103_2_2.jpg'),
             ('chars/heads/p0066_1_1.jpg', 'chars/heads/p0022_3_1.jpg')]
    for a, b in pairs:
        if not (os.path.exists(os.path.join(ROOT, a)) and os.path.exists(os.path.join(ROOT, b))):
            print('缺文件', a, b)
            continue
        print('\n%s  vs  %s' % (os.path.basename(a), os.path.basename(b)))
        votes = 0
        for _ in range(3):
            txt, _ = vlm.ask_imgs([os.path.join(ROOT, a), os.path.join(ROOT, b)], PROMPT,
                                  max_tokens=260, temperature=0.3, json_only=True)
            r = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
            ok = bool(r.get('same')) and (r.get('conf') or 0) >= 0.7
            votes += 1 if ok else 0
            print('   same=%-5s conf=%.2f  %s' % (r.get('same'), r.get('conf') or 0,
                                                  (r.get('basis') or '')[:60]))
        print('   → %d/3 判同人' % votes)


if __name__ == '__main__':
    main()
