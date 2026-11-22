# -*- coding: utf-8 -*-
"""把 chars/人物核对.html 导出的 修正.json 写回数据。

用法：
  python tools/util/apply_corrections.py            # 默认读 chars/修正.json
  python tools/util/apply_corrections.py --dry      # 只看会改什么

写入：
  data/user_names.json          改 pids / exclude（先自动备份 .bak-时间戳）
  data/person_desc_edits.json   人工确认的描述（覆盖机器描述，重跑不丢）
"""
import argparse
import io
import json
import os
import shutil
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

UN = 'data/user_names.json'
EDITS = 'data/person_desc_edits.json'


def load(p, default):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--file', default='chars/修正.json')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()

    if not os.path.exists(a.file):
        raise SystemExit('没找到 %s：在核对页点「导出修正」→ 下载，存到该路径' % a.file)

    cor = json.load(open(a.file, encoding='utf-8'))
    names = load(UN, {})
    edits = load(EDITS, {'persons': {}, 'clusters': {}})

    rename = cor.get('rename', {}) or {}
    exclude = cor.get('exclude', {}) or {}
    descs = cor.get('desc', {}) or {}
    pdescs = cor.get('person_desc', {}) or {}

    # 1) 改名：先把 pid 从所有名字里摘掉，再挂到新名字
    moves = []
    for pid, new in rename.items():
        # 无簇人物（id = NOCLUSTER_名字）：改的是名字键本身
        if pid.startswith('NOCLUSTER_'):
            old_name = pid[len('NOCLUSTER_'):]
            new_name = (new or '').strip()
            if not new_name or new_name == old_name:
                continue
            if old_name in names:
                v = names.pop(old_name)
                tgt = names.setdefault(new_name, {'pids': [], 'extra_members': [],
                                                  'note': ''})
                tgt['extra_members'] = list(dict.fromkeys(
                    tgt.get('extra_members', []) + v.get('extra_members', [])))
                tgt['note'] = (tgt.get('note', '') + ' | ' + v.get('note', '')).strip(' |')
                moves.append('%s -> %s（无簇改键）' % (old_name, new_name))
            continue
        new = (new or '').strip()
        old = None
        for nm, v in names.items():
            if pid in v.get('pids', []):
                old = nm
                break
        if old == new:
            continue
        if old:
            names[old]['pids'] = [p for p in names[old]['pids'] if p != pid]
            moves.append('%s: %s -> （摘除）' % (pid, old))
        if new:
            names.setdefault(new, {'pids': [], 'extra_members': [], 'note': ''})
            if pid not in names[new]['pids']:
                names[new]['pids'].append(pid)
            moves.append('%s -> %s' % (pid, new))

    # 2) 剔除：该簇下判错的图，记到名字的 exclude 里（不改 person_graph3）
    ex_n = 0
    for pid, imgs in exclude.items():
        nm = next((n for n, v in names.items() if pid in v.get('pids', [])), None)
        if not nm:
            continue
        arr = names[nm].setdefault('exclude', [])
        for im in imgs:
            if im not in arr:
                arr.append(im)
                ex_n += 1

    # 3) 描述
    for pid, t in descs.items():
        edits.setdefault('clusters', {})[pid] = t
    for nm, t in pdescs.items():
        edits.setdefault('persons', {})[nm] = t

    print('改名/挪动 %d 条；剔除 %d 张；簇描述 %d 条；人物描述 %d 条'
          % (len(moves), ex_n, len(descs), len(pdescs)))
    for m in moves[:20]:
        print('   ', m)
    if a.dry:
        print('（--dry，未写入）')
        return

    if os.path.exists(UN):
        bak = UN + '.bak-' + time.strftime('%Y%m%d-%H%M%S')
        shutil.copy2(UN, bak)
        print('已备份', bak)
    json.dump(names, open(UN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(edits, open(EDITS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('已写入 %s、%s' % (UN, EDITS))
    print('下一步：')
    print('   python tools/util/build_profiles.py   # 重出人物档案')
    print('   python tools/util/build_viewer.py     # 重出核对页')


if __name__ == '__main__':
    main()
