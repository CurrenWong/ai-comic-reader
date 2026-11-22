# -*- coding: utf-8 -*-
"""最后一步规范化：编号统一、残留脚本归位、引用与 run_all 调用路径修正。"""
import sys
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
TOOLS = os.path.join(ROOT, 'tools')
PIPE = os.path.join(TOOLS, 'pipeline')
UTIL = os.path.join(TOOLS, 'util')
SCRATCH = os.path.join(TOOLS, 'scratch')

# 现名 -> 终名（pipeline）
FINAL = {
    'step01_unpack.py': 'step01_unpack.py',
    'step02_ocr.py': 'step02_ocr.py',
    'step03_page_vlm.py': 'step03_page_vlm.py',
    'step04_bubbles.py': 'step04_bubbles.py',
    'step05_name_guard.py': 'step05_name_guard.py',
    'step06_heads.py': 'step06_heads.py',
    'step07_head_clusters.py': 'step07_head_clusters.py',
    'step09_cast.py': 'step09_cast.py',
    'step11_anchors.py': 'step11_anchors.py',
    'step12_apply_anchors.py': 'step12_apply_anchors.py',
    'step13_name_by_single.py': 'step13_name_by_single.py',
    'step14_attach_persons.py': 'step14_attach_persons.py',
    'step15_attach_names.py': 'step15_attach_names.py',
    'step16_attach_char_names.py': 'step16_attach_char_names.py',
    'step17_summary.py': 'step17_summary.py',
    'step18_summary_parallel.py': 'step18_summary_parallel.py',
    'step19_gallery.py': 'step19_gallery.py',
    'step20_scan_named.py': 'step20_scan_named.py',
}

# 还在 tools/ 根目录的残留
ROOT_FILES = {
    'step08_chapter_clusters.py': ('pipeline', 'step08_chapter_clusters.py'),
    'step10_rules.py': ('pipeline', 'step10_rules.py'),
    's5g_verify_persons.py': ('scratch', 's5g_verify_persons.py'),
    's5i2_scan_vote.py': ('scratch', 's5i2_scan_vote.py'),
    'patch_gitignore.py': ('scratch', 'patch_gitignore.py'),
    'patch_readme_nav.py': ('scratch', 'patch_readme_nav.py'),
    'reorg.py': ('scratch', 'reorg.py'),
    'fix_depth.py': ('scratch', 'fix_depth.py'),
    'rename_steps.py': ('scratch', 'rename_steps.py'),
    'peek.py': ('scratch', 'peek.py'),
}


def gitmv(a, b):
    subprocess.run(['git', 'mv', a, b], cwd=ROOT, capture_output=True)


def rewrite(src):
    for old, new in FINAL.items():
        src = src.replace(old, new)
        src = re.sub(r'\bimport %s\b' % re.escape(old[:-3]), 'import %s' % new[:-3], src)
        src = re.sub(r'\bfrom %s import\b' % re.escape(old[:-3]), 'from %s import' % new[:-3], src)
    # 新加入的模块名
    for old, (_d, new) in ROOT_FILES.items():
        stem_old, stem_new = old[:-3], new[:-3]
        src = src.replace("'%s'" % old, "'%s'" % new)
        src = re.sub(r'\bimport %s\b' % re.escape(stem_old), 'import %s' % stem_new, src)
        src = re.sub(r'\bfrom %s import\b' % re.escape(stem_old), 'from %s import' % stem_new, src)
    return src


def main():
    for d in (PIPE, UTIL, SCRATCH):
        os.makedirs(d, exist_ok=True)

    # 1) 根目录残留归位
    for f, (d, new) in ROOT_FILES.items():
        p = os.path.join(TOOLS, f)
        if os.path.exists(p):
            gitmv(p, os.path.join(TOOLS, d, new))

    # 2) pipeline 终名
    for old, new in FINAL.items():
        if old == new:
            continue
        p = os.path.join(PIPE, old)
        if os.path.exists(p):
            gitmv(p, os.path.join(PIPE, new))

    # 3) 全仓引用修正
    n = 0
    for base, _dirs, files in os.walk(TOOLS):
        for fn in files:
            if not fn.endswith('.py'):
                continue
            p = os.path.join(base, fn)
            s = open(p, encoding='utf-8').read()
            o = s
            s = rewrite(s)
            if s != o:
                open(p, 'w', encoding='utf-8').write(s)
                n += 1
    for fn in ('README.md', 'AGENTS.md', 'docs/REPO.md'):
        p = os.path.join(ROOT, fn)
        if os.path.exists(p):
            s = open(p, encoding='utf-8').read()
            o = s
            s = rewrite(s)
            if s != o:
                open(p, 'w', encoding='utf-8').write(s)
                n += 1

    # 4) run_all 调用路径 → pipeline/
    p = os.path.join(PIPE, 'run_all.py')
    s = open(p, encoding='utf-8').read()
    s = re.sub(r"os\.path\.join\(ROOT, 'tools', tool\)",
               "os.path.join(ROOT, 'tools', 'pipeline', tool)", s)
    s = s.replace("os.path.join(ROOT, 'tools', 's7_summary.py')",
                  "os.path.join(ROOT, 'tools', 'pipeline', 'step17_summary.py')")
    open(p, 'w', encoding='utf-8').write(s)

    print('引用修正 %d 处' % n)
    print('pipeline 现有：')
    for f in sorted(os.listdir(PIPE)):
        print('   ', f)


if __name__ == '__main__':
    main()
