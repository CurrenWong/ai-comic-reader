# -*- coding: utf-8 -*-
"""一次性重构：整理 tools/ 为 pipeline + util + scratch 三层，统一命名，清理死代码。

执行：
  python tools/util/reorg.py --dry      只看计划
  python tools/util/reorg.py --apply    真做
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, 'tools')

# 旧名 -> (新目录, 新名)
MOVE = {
    # —— 主线 ——
    'step01_unpack.py':        ('pipeline', 'step01_unpack.py'),
    'step02_ocr.py':            ('pipeline', 'step02_ocr.py'),
    'step03_page_vlm.py':           ('pipeline', 'step03_page_vlm.py'),
    'step04_bubbles.py':        ('pipeline', 'step04_bubbles.py'),
    'step05_name_guard.py':     ('pipeline', 'step05_name_guard.py'),
    'step06_heads.py':         ('pipeline', 'step06_heads.py'),
    'step07_head_clusters.py': ('pipeline', 'step07_head_clusters.py'),
    'step09_cast.py': ('pipeline', 'step09_cast.py'),
    '09_rules.py':     ('pipeline', '09_rules.py'),
    'step11_anchors.py':         ('pipeline', 'step11_anchors.py'),
    'step12_apply_anchors.py':  ('pipeline', 'step12_apply_anchors.py'),
    'step13_name_by_single.py': ('pipeline', 'step13_name_by_single.py'),
    'step14_attach_persons.py': ('pipeline', 'step14_attach_persons.py'),
    'step15_attach_names.py':  ('pipeline', 'step15_attach_names.py'),
    'step16_attach_char_names.py':   ('pipeline', 'step16_attach_char_names.py'),
    'step17_summary.py':        ('pipeline', 'step17_summary.py'),
    'step18_summary_parallel.py':       ('pipeline', 'step18_summary_parallel.py'),
    'step19_gallery.py':        ('pipeline', 'step19_gallery.py'),
    'step20_scan_named.py':    ('pipeline', 'step20_scan_named.py'),
    'run_all.py':            ('pipeline', 'run_all.py'),
    'vlm.py':               ('pipeline', 'vlm.py'),
    # —— 工具 ——
    'overview.py':          ('util', 'overview.py'),
    'stats.py':             ('util', 'stats.py'),
    'merge_final.py':       ('util', 'merge_final.py'),
    'merge_map.py':         ('util', 'merge_map.py'),
    'final_report.py':      ('util', 'final_report.py'),
    'name_person.py':       ('util', 'name_person.py'),
    'export_to_name.py':    ('util', 'export_to_name.py'),
    'import_names.py':      ('util', 'import_names.py'),
    'cards_for.py':         ('util', 'cards_for.py'),
    'member_sheet.py':      ('util', 'member_sheet.py'),
    'sheets.py':            ('util', 'sheets.py'),
    'seed_picker.py':       ('util', 'seed_picker.py'),
    'auto_seed.py':         ('util', 'auto_seed.py'),
    'gallery_find.py':      ('util', 'gallery_find.py'),
    'gallery_sheet.py':     ('util', 'gallery_sheet.py'),
    'person_table.py':      ('util', 'person_table.py'),
    'pair_check.py':        ('util', 'pair_check.py'),
    'assign_check.py':      ('util', 'assign_check.py'),
    'split_members.py':     ('util', 'split_members.py'),
    'show_facts.py':        ('util', 'show_facts.py'),
    'next_targets.py':      ('util', 'next_targets.py'),
    'repo_stats.py':        ('util', 'repo_stats.py'),
    'tidy.py':              ('util', 'tidy.py'),
}

# 直接删除的死代码（被取代或路线已证伪）
DELETE = [
    's2_castrefs.py',        # 关系图裁角色：bbox 全糊
    's2_char_crops.py',      # 被 06_heads 取代
    's2_face_seed.py',       # 路线证伪
    's5c_face_match.py',     # 被 19_scan_named 取代
    's5d_consolidate.py',    # 被 07/08 取代
    's5f_chapter_cast.py',   # v1 有排序 bug，被 08_cast 取代
    's5h_group_merge.py',    # 被 07/08 取代
    's5i_scan_person.py',    # v1 单种子，被 19_scan_named 取代
    's6_page_ref.py',        # 关系图当参照图：证伪
    's9_name_infer.py',      # 噪声太大，被 12_name_by_single 取代
    's9b_who_cards.py',      # 被 util/cards_for 取代
    's9c_person_named.py',   # 被 util/merge_final 取代
    's9f_named_report.py',   # 被 util/final_report 取代
    's5_name_sheet.py',      # 被 util/sheets 取代
    'check_q01_q04.py',      # 一次性核对，移入 scratch
]

TO_SCRATCH = ['check_q01_q04.py']

BOOTSTRAP = """import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
"""


def stem_map():
    m = {}
    for old, (_d, new) in MOVE.items():
        m[os.path.splitext(old)[0]] = os.path.splitext(new)[0]
    return m


def rewrite_refs(path):
    """把脚本里对旧文件名的引用改成新名。"""
    src = open(path, encoding='utf-8').read()
    orig = src
    sm = stem_map()
    for old, (_d, new) in MOVE.items():
        src = src.replace(old, new)
    # import 形式：import step07_head_clusters -> import head_clusters
    for old_stem, new_stem in sm.items():
        src = re.sub(r'\bimport %s\b' % re.escape(old_stem), 'import %s' % new_stem, src)
        src = re.sub(r'\bfrom %s import\b' % re.escape(old_stem),
                     'from %s import' % new_stem, src)
    if src != orig:
        open(path, 'w', encoding='utf-8').write(src)
        return True
    return False


def fix_bootstrap(path):
    """统一 sys.path 引导：脚本自身目录 + tools/pipeline。"""
    src = open(path, encoding='utf-8').read()
    need = ("sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))" in src
            and "'pipeline'" in src)
    if need:
        return False
    src = re.sub(r"sys\.path\.insert\(0, os\.path\.join\(ROOT, 'tools'\)\)\n", '', src)
    src = re.sub(r"sys\.path\.insert\(0, os\.path\.join\(ROOT, 'tools', 'pipeline'\)\)\n", '', src)
    src = re.sub(r"sys\.path\.insert\(0, os\.path\.join\(ROOT_DIR, 'tools'\)\)\n", '', src)
    src = re.sub(r"sys\.path\.insert\(0, os\.path\.join\(sys_path\)\)\n", '', src)
    src = re.sub(r"sys\.path\.insert\(0, os\.path\.join\(ROOT, 'tools'\)\)\n", '', src)
    # 在 ROOT 定义之后插入统一引导
    m = re.search(r"^ROOT = .*$", src, re.M)
    if m and 'pipeline' not in src:
        ins = ("\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n"
               "sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))\n")
        src = src[:m.end()] + ins + src[m.end():]
        open(path, 'w', encoding='utf-8').write(src)
        return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()

    moves, deletes, scratches = [], [], []
    for f in sorted(os.listdir(TOOLS)):
        if not f.endswith('.py'):
            continue
        if f in MOVE:
            moves.append((f, MOVE[f]))
        elif f in DELETE:
            deletes.append(f)

    print('计划移动 %d 个、删除 %d 个' % (len(moves), len(deletes)))
    for o, (d, n) in moves:
        print('   %-26s -> %s/%s' % (o, d, n))
    for f in deletes:
        print('   删除 %s' % f)
    if a.dry:
        return

    for d in ('pipeline', 'util', 'scratch'):
        os.makedirs(os.path.join(TOOLS, d), exist_ok=True)

    for o, (d, n) in moves:
        src = os.path.join(TOOLS, o)
        dst = os.path.join(TOOLS, d, n)
        if os.path.exists(src):
            subprocess.run(['git', 'mv', src, dst], cwd=ROOT, capture_output=True)
    for f in deletes:
        p = os.path.join(TOOLS, f)
        if os.path.exists(p):
            if f in TO_SCRATCH:
                shutil.move(p, os.path.join(TOOLS, 'scratch', f))
            else:
                subprocess.run(['git', 'rm', '-q', p], cwd=ROOT, capture_output=True)

    # 重写引用与引导
    fixed = 0
    for base, _dirs, files in os.walk(TOOLS):
        if 'scratch' in base:
            continue
        for fn in files:
            if fn.endswith('.py'):
                if rewrite_refs(os.path.join(base, fn)):
                    fixed += 1
                if fix_bootstrap(os.path.join(base, fn)):
                    fixed += 1
    print('重写引用/引导 %d 处' % fixed)
    print('完成。目录：tools/pipeline（主线）, tools/util（工具）, tools/scratch（归档）')


if __name__ == '__main__':
    main()
