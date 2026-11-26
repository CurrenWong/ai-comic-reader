# -*- coding: utf-8 -*-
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


def _chapter_map():
    """页号 → 章节名（权威记录里没有 chapter 字段，由此补齐；step07/step10 要用）。"""
    p = os.path.join(ROOT, 'data', 'index.json')
    if not os.path.exists(p):
        return {}
    with open(p, encoding='utf-8') as f:
        import json as _j
        ent = _j.load(f).get('entries') or []
    return {int(e['page']): e.get('chapter') for e in ent if e.get('page') is not None}


def load(path=None):
    """读成记录列表，并补齐 chapter（缺字段时从 data/index.json 反查）。"""
    import json as _j
    p = resolve(path)
    with open(p, encoding='utf-8') as f:
        rows = [_j.loads(l) for l in f if l.strip()]
    cm = None
    for r in rows:
        if not r.get('chapter'):
            if cm is None:
                cm = _chapter_map()
            r['chapter'] = cm.get(int(r['page']))
    return rows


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
