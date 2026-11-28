# -*- coding: utf-8 -*-
"""最终版：13 个交付文件逐个上传 tmpfile.link（ASCII 文件名 + 重试 + 逐个校验），
   再生成并上传 links.md 清单。"""
import io
import json
import os
import shutil
import subprocess
import time

os.chdir(r'D:\Project\AI_comic_reader')
SRC = 'data/tmp/interp5c'
WORK = 'data/tmp/tf_upload'
os.makedirs(WORK, exist_ok=True)
PAGES = ['0048', '0236', '0718', '0875', '0957']
ITEMS = []
for pg in PAGES:
    ITEMS.append((os.path.join(SRC, 'p%s_解读框版v2.jpg' % pg), 'page%s_v2_boxed.jpg' % pg))
for pg in PAGES:
    ITEMS.append((os.path.join(SRC, 'p%s_p与h对照.jpg' % pg), 'page%s_ph_compare.jpg' % pg))
ITEMS += [(os.path.join(SRC, 'p0957_下半_放大.jpg'), 'page0957_closeup.jpg'),
          ('docs/png/五页解读流程测试_完整重跑.png', 'interp_report.png'),
          ('docs/png/解读流水线.png', 'interp_pipeline_doc.png'),
          ('docs/解读流水线.md', 'interp_pipeline.md')]


def upload(path, tries=4):
    last = {}
    for i in range(tries):
        r = subprocess.run(['curl', '-s', '-X', 'POST', '-F', 'file=@%s' % path,
                            'https://tmpfile.link/api/upload'], capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        t = (r.stdout or '').strip()
        try:
            d = json.loads(t)
        except Exception:
            d = {'raw': t[:120]}
        if d.get('downloadLink'):
            return d
        last = d
        time.sleep(2 + 2 * i)
    return last


def verify(url, expect):
    r = subprocess.run(['curl', '-s', '-o', 'NUL', '-w', '%{http_code} %{size_download}', '-L', url],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = (r.stdout or '').strip().split()
    return (len(out) > 1 and out[0] == '200' and int(out[1]) == expect), out


lines = ['# 交付文件链接（tmpfile.link 匿名上传，7 天后自动删除）', '',
         'tmpfile.link 当前**拒收压缩包/二进制**（zip/tar/gz/bin 均报 Failed to store），',
         '因此 13 个文件逐个上传。zip 原文在 `Y:\\copawdata\\五页解读_口径A全套.zip` 可本地取。', '',
         '| 文件 | 大小 | 链接 | 校验 |', '|---|---|---|---|']
ok = 0
for src, name in ITEMS:
    if not os.path.exists(src):
        lines.append('| `%s` | — | **缺失** | — |' % name)
        continue
    w = os.path.join(WORK, name)
    shutil.copy2(src, w)
    d = upload(w)
    link = d.get('downloadLink') or ''
    if not link:
        lines.append('| `%s` | %.1f MB | **上传失败**：%s | — |'
                     % (name, os.path.getsize(src) / 1048576, (d.get('raw') or '')[:60]))
        print('[FAIL] %-26s %s' % (name, (d.get('raw') or '')[:60]))
        continue
    good, chk = verify(link, os.path.getsize(src))
    lines.append('| `%s` | %.1f MB | %s | %s |' % (name, os.path.getsize(src) / 1048576,
                                                  link, 'HTTP %s · %s 字节' % (chk[0], chk[1])))
    ok += 1
    print('[OK  ] %-26s %s' % (name, link))
    time.sleep(1)

lp = os.path.join(WORK, 'links.md')
io.open(lp, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
d = upload(lp)
link = d.get('downloadLink')
if link:
    good, chk = verify(link, os.path.getsize(lp))
    print('\n[清单 links.md] %s  校验 HTTP %s · %s 字节' % (link, chk[0], chk[1]))
else:
    print('\n[清单] 上传失败: %s' % (d.get('raw') or '')[:150])
print('成功 %d / %d' % (ok, len(ITEMS)))
