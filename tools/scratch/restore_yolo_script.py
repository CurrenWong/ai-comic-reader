# -*- coding: utf-8 -*-
"""复原 heads_yolo_verify.py（从 git 0da1d6f 取回）并加 --outdir / 逗号页列表，
   保证不覆盖正式 chars/temp/heads_v4。"""
import io
import os
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')
src = subprocess.run(['git', 'show', '0da1d6f:tools/util/heads_yolo_verify.py'],
                     capture_output=True, text=True, encoding='utf-8').stdout
assert 'heads_yolo_verify' or 'head_v20s_model' in src, 'git 取回失败'

# 1) 加 --outdir
src = src.replace(
    "    ap.add_argument('--out', default=REC)",
    "    ap.add_argument('--out', default=REC)\n"
    "    ap.add_argument('--outdir', default=OUTDIR,\n"
    "                    help='裁图输出目录（默认 chars/temp/heads_v4）')")
src = src.replace(
    "    lo, hi = [int(x) for x in a.pages.split('-')] if '-' in a.pages else \\\n"
    "        (int(a.pages), int(a.pages))",
    "    global OUTDIR\n"
    "    OUTDIR = a.outdir\n"
    "    if ',' in a.pages:\n"
    "        want = {int(x) for x in a.pages.split(',') if x.strip()}\n"
    "    else:\n"
    "        lo, hi = [int(x) for x in a.pages.split('-')] if '-' in a.pages else \\\n"
    "            (int(a.pages), int(a.pages))\n"
    "        want = None")
src = src.replace(
    "        pg = int(r['page'])\n"
    "        if not (lo <= pg <= hi):\n"
    "            continue",
    "        pg = int(r['page'])\n"
    "        if want is not None:\n"
    "            if pg not in want:\n"
    "                continue\n"
    "        elif not (lo <= pg <= hi):\n"
    "            continue")
src = src.replace(
    "    print('页 %d–%d，格 %d 个，conf=%.2f，放大 %d×'\n"
    "          % (lo, hi, len(jobs), a.conf, a.scale), flush=True)",
    "    print('页 %s，格 %d 个，conf=%.2f，放大 %d× -> %s'\n"
    "          % (a.pages, len(jobs), a.conf, a.scale, OUTDIR), flush=True)")

os.makedirs('tools/util', exist_ok=True)
with io.open('tools/util/heads_yolo_verify.py', 'w', encoding='utf-8') as f:
    f.write(src)
print('复原并打补丁 -> tools/util/heads_yolo_verify.py（%d 行）' % len(src.splitlines()))
for k in ['--outdir', 'want = None', 'a.pages, len(jobs)']:
    print('  补丁点 %-22s %s' % (k, 'OK' if k in src else '缺失!'))
