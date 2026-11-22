# -*- coding: utf-8 -*-
"""归置一次性脚本与过时数据。"""
import sys
import os
import shutil


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))


SCRATCH = ['patch_assign.py', 'patch_auto_seed.py', 'patch_cards.py', 'patch_face.py',
           'patch_m1_order.py', 'patch_merge.py', 'patch_merge2.py', 'patch_merge3.py',
           'patch_s5j.py', 'patch_s6c.py', 'patch_s7.py', 'patch_s7b.py', 'patch_s9e.py',
           'patch_s9e2.py', 'patch_sheet.py', 'dbg_vol.py', 'split_sheet.py',
           'check_guard.py', 'probe_models.py', 'probe_embed.py', 'probe_face.py',
           'probe_head.py', 'cast_sheet.py', 'compare_three.py', 'cand_sheet.py',
           'find_stale.py', 'drop_stale.py']

SUPERSEDED = ['person_graph.json', 'person_graph2.json', 'casts.json', 'persons.json',
              'face_match.json', 'scan_Q01.json', 'scan2_Q01.json', 'seeds.json',
              'person_clusters.json', 'clusters.json', 'pages.vlm2.jsonl',
              'person_named.json', 'split_Q02.json', 'stale_pages.json']


def main():
    os.makedirs(os.path.join(ROOT, 'tools', 'scratch'), exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'data', '_superseded'), exist_ok=True)
    n = 0
    for f in SCRATCH:
        src = os.path.join(ROOT, 'tools', f)
        if os.path.exists(src):
            shutil.move(src, os.path.join(ROOT, 'tools', 'scratch', f))
            n += 1
    m = 0
    for f in SUPERSEDED:
        src = os.path.join(ROOT, 'data', f)
        if os.path.exists(src):
            shutil.move(src, os.path.join(ROOT, 'data', '_superseded', f))
            m += 1
    print('移到 tools/scratch: %d ｜ 移到 data/_superseded: %d' % (n, m))


if __name__ == '__main__':
    main()
