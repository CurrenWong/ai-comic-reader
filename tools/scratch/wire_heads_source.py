# -*- coding: utf-8 -*-
"""① 把权威头图记录落成入库文件 data/heads_v4.jsonl
   ② 新增 tools/pipeline/heads_source.py（唯一来源解析）
   ③ 给下游 7 步（step07/09/10/13/14/16/20）换成权威来源
   ④ 立刻验证：旧来源 vs 新来源，头图文件在磁盘上的存活率
"""
import io
import json
import os
import shutil

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

# ---------- ① 权威记录入库 ----------
src = 'data/tmp/heads_full.jsonl'
dst = 'data/heads_v4.jsonl'
shutil.copyfile(src, dst)
print('① 权威记录：%s → %s（%.2f MB）'
      % (src, dst, os.path.getsize(dst) / 1048576))

# ---------- ② 来源解析模块 ----------
mod = '''# -*- coding: utf-8 -*-
"""头图记录（heads）来源 —— **唯一入口**，别在步骤里硬写路径。

权威：`data/heads_v4.jsonl`（= step06_heads.py 用专用检测模型切出来的全库 4274 格 /
      3387 头，头图在 `chars/temp/heads_v4/`，2026-11-26 随管线修正一并入库）
旧版：`data/heads.jsonl`（只有 298 页那份 VLM 直切残留，且它引用的 `chars/heads/`
      已移入 `_trash` → **文件不存在，会崩**）——只在权威缺失时兜底。

用法：
    from heads_source import resolve
    HEADS = resolve()                 # 自动选（推荐）
    HEADS = resolve(argv_heads_path)  # 命令行显式覆盖优先
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AUTHORITY = os.path.join(ROOT, 'data', 'heads_v4.jsonl')
LEGACY = os.path.join(ROOT, 'data', 'heads.jsonl')


def resolve(path=None):
    """显式路径 > 权威 > 旧版。"""
    if path and os.path.exists(path):
        return os.path.abspath(path)
    if os.path.exists(AUTHORITY):
        return AUTHORITY
    return LEGACY


def load(path=None):
    """读成记录列表。"""
    p = resolve(path)
    with open(p, encoding='utf-8') as f:
        return [json.loads(l) for l in f if l.strip()]


def iter_heads(path=None):
    """逐头产出（补上 page/panel/chapter），省内存。"""
    for r in load(path):
        for h in r.get('heads') or []:
            if not h.get('file'):
                continue
            d = dict(h)
            d['page'] = r.get('page')
            d['panel'] = r.get('panel')
            d['chapter'] = r.get('chapter')
            yield d
'''
io.open('tools/pipeline/heads_source.py', 'w', encoding='utf-8').write(mod)
print('② 写出 tools/pipeline/heads_source.py')

# ---------- ③ 下游换源 ----------
OLD = "HEADS = os.path.join(ROOT, 'data', 'heads.jsonl')"
NEW = ("# 权威来源 = data/heads_v4.jsonl（step06 产出的全库切头记录，详见 heads_source.py）\n"
       "sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n"
       "import heads_source  # noqa: E402\n"
       "HEADS = heads_source.resolve()")
TARGETS = ['step07_head_clusters.py', 'step09_cast.py', 'step10_rules.py',
           'step13_name_by_single.py', 'step14_attach_persons.py',
           'step16_attach_char_names.py', 'step20_scan_named.py']
for t in TARGETS:
    p = os.path.join('tools', 'pipeline', t)
    s = io.open(p, encoding='utf-8').read()
    if OLD not in s:
        print('   ! %s 未命中（跳过）' % t)
        continue
    io.open(p, 'w', encoding='utf-8').write(s.replace(OLD, NEW))
    print('   ✓ %s 已换源' % t)

# ---------- ④ 验证：旧 vs 新，文件存活率 ----------
print('\n④ 验证（头图文件是否真的在磁盘上）')
for name, path in [('旧 data/heads.jsonl', 'data/heads.jsonl'),
                   ('权威 data/heads_v4.jsonl', 'data/heads_v4.jsonl')]:
    rows = [json.loads(l) for l in io.open(path, encoding='utf-8') if l.strip()]
    files = [h['file'] for r in rows for h in (r.get('heads') or []) if h.get('file')]
    ok = sum(1 for f in files if os.path.exists(f))
    print('   %-22s 格 %4d ｜头 %4d ｜文件存在 %4d/%4d = %.1f%% ｜ 样例 %s'
          % (name, len(rows), len(files), ok, len(files), 100 * ok / max(1, len(files)),
             files[0]))
