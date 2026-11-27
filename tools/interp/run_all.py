# -*- coding: utf-8 -*-
"""解读流水线一键重跑（把 2026-11-27 定稿的口径固化成可复现步骤）

用法：
  python tools/interp/run_all.py                      # 全跑（第 1 步会调用 VLM，约 6 次）
  python tools/interp/run_all.py --from 2             # 跳过需要 API 的第一步，用已有 C/E 结果重出交付物
  python tools/interp/run_all.py --pages 48,236,718,875,957 --outdir data/tmp/interp5c

步骤（顺序固定，第 6 步必须在第 4 步之后：口径 A 的 label 需要重画才生效）：
  1 run_pages       B 台词（本地）→ C 联合判定（VLM）→ 漏格补切（本地）→ D 匹配 → E 叙事（VLM）→ F 校验
  2 render_sheets   建/补"头身份缓存"并画双图层框版
  3 recalc_match    用模板匹配后的真实坐标重算 p↔h 匹配（头中心落在人框内即匹配）
  4 apply_policy    应用身份口径 A（只信头框；擦线标疑似；裁图判定只作参考）
  5 update_stat     把 D 层统计回写 stat.json（让报告与图口径一致）
  6 render_sheets   按口径 A 重画框版（label/label_col）
  7 render_report   生成报告 md
  8 md2png          报告转 PNG
  9 render_ph_compare 逐页 p↔h 实拍对照图
 10 pack            打包交付 zip
 11 verify_zip      校验 zip 与磁盘逐文件 CRC 一致
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

_ap = argparse.ArgumentParser()
_ap.add_argument('--pages', default='48,236,718,875,957')
_ap.add_argument('--outdir', default='data/tmp/interp5c')
_ap.add_argument('--report', default='docs/五页解读流程测试_完整重跑.md')
_ap.add_argument('--from', dest='frm', type=int, default=1)
_ap.add_argument('--to', dest='to', type=int, default=11)
_A = _ap.parse_args()
PY = sys.executable
PG = _A.pages
O = _A.outdir


def steps():
    yield (1, 'run_pages', [PY, '-u', 'tools/interp/run_pages.py', '--pages', PG, '--outdir', O],
           'B/C/D/E/F（C 与 E 需 VLM）')
    yield (2, 'render_sheets', [PY, '-u', 'tools/interp/render_sheets.py', '--pages', PG,
                                '--outdir', O], '建头身份缓存 + 画双图层框版')
    yield (3, 'recalc_match', [PY, '-u', 'tools/interp/recalc_match.py', '--pages', PG,
                               '--outdir', O], '按模板匹配坐标重算 p↔h 匹配')
    yield (4, 'apply_policy', [PY, '-u', 'tools/interp/apply_policy.py', '--pages', PG,
                               '--outdir', O], '应用身份口径 A')
    yield (5, 'update_stat', [PY, '-u', 'tools/interp/update_stat.py', '--pages', PG,
                              '--outdir', O], '回写 stat.json')
    yield (6, 'render_sheets', [PY, '-u', 'tools/interp/render_sheets.py', '--pages', PG,
                                '--outdir', O], '按口径 A 重画框版')
    yield (7, 'render_report', [PY, '-u', 'tools/interp/render_report.py', '--dir', O,
                                '--pages', PG, '--out', _A.report], '生成报告 md')
    yield (8, 'md2png', [PY, '-u', 'tools/util/md2png.py', _A.report], '报告转 PNG')
    for pg in [int(x) for x in PG.split(',') if x.strip()]:
        yield (9, 'render_ph_compare', [PY, '-u', 'tools/interp/render_ph_compare.py', str(pg)],
               'p↔h 对照图 p%d' % pg)
    yield (10, 'pack', [PY, '-u', 'tools/interp/pack.py', '--outdir', O], '打包交付 zip')
    yield (11, 'verify_zip', [PY, '-u', 'tools/interp/verify_zip.py', '--outdir', O], '校验 zip')


fail = 0
for no, name, cmd, why in steps():
    if no < _A.frm or no > _A.to:
        continue
    print('\n=== [%d] %s — %s' % (no, name, why), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    tail = [l for l in (r.stdout or '').strip().splitlines() if l.strip()]
    for l in tail[-6:]:
        print('    %s' % l)
    if r.returncode != 0:
        fail += 1
        print('    ✗ 返回码 %d\n%s' % (r.returncode, (r.stderr or '')[-800:]))
print('\n完成：%s' % ('全部步骤成功' if fail == 0 else '%d 步失败' % fail))
sys.exit(1 if fail else 0)
