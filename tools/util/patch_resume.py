# -*- coding: utf-8 -*-
"""给 heads_yolo_verify 加：断点续跑（跳过已完成的格）+ 单候选免 VLM 校验。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\heads_yolo_verify.py'
s = io.open(P, encoding='utf-8').read()

if 'SKIP_DONE' not in s:
    s = s.replace("LOCK = threading.Lock()", "LOCK = threading.Lock()\nSKIP_DONE = set()")

    # 单候选且高分 → 直接采纳，不调 VLM
    s = s.replace("""    crops = [big.crop((a, b, c, d)) for a, b, c, d, _s in cand]""",
                  """    # 省时：只有 1 个候选且置信度高时，跳过 VLM 校验
    if len(cand) == 1 and cand[0][4] >= 0.5:
        a, b, c, d, sc = cand[0]
        crop = big.crop((a, b, c, d))
        os.makedirs(os.path.join(ROOT, OUTDIR), exist_ok=True)
        fn = '%04d_%s_1.jpg' % (row['page'], pn['id'])
        crop.save(os.path.join(ROOT, OUTDIR, fn), quality=93)
        return {'key': key, 'page': row['page'], 'panel': pn['id'],
                'n_cand': 1, 'heads': [{'i': 1, 'bbox': [a, b, c, d],
                                        'score': round(sc, 3), 'desc': '',
                                        'file': '%s/%s' % (OUTDIR, fn),
                                        'size': list(crop.size)}],
                'rejected': [], 'note': 'auto'}

    crops = [big.crop((a, b, c, d)) for a, b, c, d, _s in cand]""")

    # 断点续跑：读已有结果的 key
    s = s.replace("""    SCALE[0] = a.scale""",
                  """    SCALE[0] = a.scale
    if os.path.exists(a.out):
        for line in io.open(a.out, encoding='utf-8'):
            try:
                SKIP_DONE.add(json.loads(line)['key'])
            except Exception:
                pass
        print('已完成跳过 %d 格' % len(SKIP_DONE))""")

    s = s.replace("""        for rec in ex.map(work, jobs):""",
                  """        for rec in ex.map(work, jobs):
            if rec['key'] in SKIP_DONE:
                continue""")

    io.open(P, 'w', encoding='utf-8').write(s)

import ast
ast.parse(io.open(P, encoding='utf-8').read())
print('ok：续跑 + 单候选免校验 已加')
