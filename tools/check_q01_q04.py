# -*- coding: utf-8 -*-
"""核对 Q01 与 Q04 是否同一人（并排图 + 三票验证）。"""
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import vlm  # noqa: E402

GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')
PROMPT = """第 1 张与第 2 张都是同一部漫画里的人物头部特写。

判断：是不是同一个人？只输出 JSON：
{"same": true/false, "conf": 0.0, "basis": "发型/发色/配饰的具体差异或一致之处"}

注意：同一角色可能有不同年龄段或不同装扮；若只有发色相同、发型结构完全不同，判 false。"""


def main():
    g = json.load(open(GRAPH, encoding='utf-8'))
    by = {p['id']: p for p in g['persons']}
    a, b = by['Q01'], by['Q04']
    print('Q01', a['rep_desc'])
    for m in a['members'][:6]:
        print('    ', m)
    print('Q04', b['rep_desc'])
    for m in b['members'][:6]:
        print('    ', m)

    # 并排图
    ims = []
    for p in (a, b):
        for f in p['members'][:5]:
            fp = os.path.join(ROOT, f)
            if os.path.exists(fp):
                ims.append((p['id'], f, Image.open(fp).convert('RGB')))
    CW, CH = 150, 170
    sheet = Image.new('RGB', (CW * 5 + 10, CH * 2 + 30), (252, 251, 248))
    d = ImageDraw.Draw(sheet)
    for i, (pid, f, im) in enumerate(ims[:10]):
        im.thumbnail((CW - 8, CH - 20))
        x, y = 6 + (i % 5) * CW, 6 + (i // 5) * (CH + 12)
        sheet.paste(im, (x, y))
        d.text((x, y + CH - 18), pid, fill=(180, 50, 40))
    out = os.path.join(ROOT, 'chars', 'q01_vs_q04.jpg')
    sheet.save(out, quality=92)
    print('->', out, sheet.size)

    # 三票
    sa = [os.path.join(ROOT, f) for f in a['members'][:2] if os.path.exists(os.path.join(ROOT, f))]
    sb = [os.path.join(ROOT, f) for f in b['members'][:2] if os.path.exists(os.path.join(ROOT, f))]
    votes = 0
    for x in sa:
        for y in sb:
            try:
                txt, _ = vlm.ask_imgs([x, y], PROMPT, max_tokens=260, temperature=0.0,
                                      json_only=True)
                r = json.loads(re.search(r'\{.*\}', txt, re.S).group(0))
                ok = bool(r.get('same')) and (r.get('conf') or 0) >= 0.8
                votes += 1 if ok else 0
                print('  %s vs %s -> %s %.2f %s' % (os.path.basename(x), os.path.basename(y),
                                                    r.get('same'), r.get('conf') or 0,
                                                    (r.get('basis') or '')[:40]))
            except Exception as e:
                print('  ERR', str(e)[:50])
    print('共 %d 对比较，判同人 %d' % (len(sa) * len(sb), votes))


if __name__ == '__main__':
    main()
