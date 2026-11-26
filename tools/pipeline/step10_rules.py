# -*- coding: utf-8 -*-
"""S9g 按外观描述规则筛人（人工给规则，机器执行）。

比图像比对可靠的地方：描述来自模型看图后的文字，特征词可精确控制。
用法：
  python tools/s9g_desc_rule.py --name 无限 --must 蓝 --any 绷带,布带,头带,白布 --out ...
"""
import sys
import argparse
import json
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

# 权威来源 = data/heads_v4.jsonl（step06 产出的全库切头记录，详见 heads_source.py）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heads_source  # noqa: E402
HEADS = heads_source.resolve()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', required=True)
    ap.add_argument('--must', default='', help='必须包含的词，逗号分隔（全部满足）')
    ap.add_argument('--any', default='', help='任一包含即可，逗号分隔')
    ap.add_argument('--not', dest='neg', default='', help='包含则排除')
    a = ap.parse_args()

    must = [x for x in a.must.split(',') if x]
    anys = [x for x in a.any.split(',') if x]
    negs = [x for x in a.not_.split(',')] if False else [x for x in a.neg.split(',') if x]

    hits = []
    for line in open(HEADS, encoding='utf-8'):
        r = json.loads(line)
        for h in r['heads']:
            d = h.get('desc') or ''
            if must and not all(m in d for m in must):
                continue
            if anys and not any(x in d for x in anys):
                continue
            if negs and any(x in d for x in negs):
                continue
            hits.append({'page': r['page'], 'panel': r['panel'], 'file': h['file'],
                         'desc': d, 'chapter': r['chapter']})

    pages = sorted({h['page'] for h in hits})
    print('%s：命中 %d 个头，覆盖 %d 页' % (a.name, len(hits), len(pages)))
    print('  页号', pages)
    json.dump({'name': a.name, 'rule': {'must': must, 'any': anys, 'not': negs},
               'hits': hits, 'pages': pages},
              open(os.path.join(ROOT, 'data', 'rule_%s.json' % a.name), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    if hits:
        cols, cw, chh = 6, 165, 185
        rows = (len(hits) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * cw + 10, rows * (chh + 20) + 10), (252, 251, 248))
        dr = ImageDraw.Draw(sheet)
        for i, h in enumerate(hits[:36]):
            x, y = 6 + (i % cols) * cw, 6 + (i // cols) * (chh + 20)
            fp = os.path.join(ROOT, h['file'])
            if os.path.exists(fp):
                im = Image.open(fp).convert('RGB')
                im.thumbnail((cw - 8, chh - 6))
                sheet.paste(im, (x, y))
            dr.text((x + 2, y + chh), 'p%d' % h['page'], fill=(30, 30, 30))
        out = os.path.join(ROOT, 'chars', 'rule_%s.jpg' % a.name)
        sheet.save(out, quality=90)
        print('->', out, sheet.size)


if __name__ == '__main__':
    main()
