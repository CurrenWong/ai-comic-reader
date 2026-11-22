# -*- coding: utf-8 -*-
"""全量重切头（可断点续跑）+ 自动质检报告。不替换旧数据。

用法：
  python tools/util/rerun_heads_all.py --workers 8
中断后重跑同一命令即可续上（已完成的格会跳过）。

产出：
  chars/heads_new/*.jpg       新裁图
  data/tmp/heads_all.jsonl    新头记录
  data/tmp/heads_report.md    质检报告（黑边/宽高比/数量对比）
"""
import argparse
import io
import json
import os
import subprocess
import sys
import time

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
PY = sys.executable


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=8)
    a = ap.parse_args()

    t0 = time.time()
    cmd = [PY, 'tools/pipeline/step06_heads.py', '--workers', str(a.workers),
           '--heads-dir', 'chars/heads_new', '--out', 'data/tmp/heads_all.jsonl']
    print('开始：', ' '.join(cmd), flush=True)
    r = subprocess.run(cmd)
    dt = (time.time() - t0) / 60
    print('耗时 %.1f 分钟，退出码 %d' % (dt, r.returncode))

    # —— 质检 ——
    from PIL import Image

    def stats(path):
        n, bl, ar = 0, [], []
        for line in io.open(path, encoding='utf-8'):
            rec = json.loads(line)
            for h in rec['heads']:
                p = h['file']
                if not os.path.exists(p):
                    continue
                w, hh = h['size']
                g = Image.open(p).convert('L').resize((40, 40))
                px = list(g.getdata())
                n += 1
                bl.append(100.0 * sum(1 for v in px if v < 18) / len(px))
                ar.append(max(w, hh) / max(1.0, min(w, hh)))
        bl.sort()
        ar.sort()
        return n, (sum(bl) / n if n else 0), (ar[len(ar) // 2] if ar else 0), \
            (bl[len(bl) // 2] if bl else 0), (bl[int(len(bl) * 0.9)] if bl else 0)

    old = stats('data/heads.jsonl')
    new = stats('data/tmp/heads_all.jsonl')

    lines = ['# 头框重切质检', '',
             '| 版本 | 头数 | 平均黑%% | 黑%%中位 | 黑%%90分位 | 宽高中位 |',
             '|---|---|---|---|---|---|']
    for tag, s in (('旧', old), ('新', new)):
        lines.append('| %s | %d | %.1f | %.1f | %.1f | %.2f |'
                     % (tag, s[0], s[1], s[3], s[4], s[2]))
    lines += ['', '> 黑%% = 裁图里纯黑像素占比；宽高中位越接近 0.7–0.9 越像人头。']
    io.open('data/tmp/heads_report.md', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    print('\n报告：data/tmp/heads_report.md')
    print('确认无误后替换：python tools/util/swap_heads.py')


if __name__ == '__main__':
    main()
