# -*- coding: utf-8 -*-
"""把核对台导出的「命名结果.json」写回人物表。

用法：
  python tools/util/apply_review.py --file chars/命名结果.json [--dry]
"""
import argparse
import io
import json
import os
import shutil
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

CL = 'data/tmp/clusters_v2.json'
NAMES = 'data/names_k.json'
FILES = 'data/names_k_files.json'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--file', default='chars/命名结果.json')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()

    if not os.path.exists(a.file):
        raise SystemExit('没找到 %s：在核对台点「导出命名结果」→「下载 JSON」' % a.file)
    res = json.load(open(a.file, encoding='utf-8'))

    clusters = {c['id']: c for c in json.load(open(CL, encoding='utf-8'))}
    names = json.load(open(NAMES, encoding='utf-8'))
    person_files = json.load(open(FILES, encoding='utf-8'))

    names_map = res.get('names') or {}
    exclude = res.get('exclude') or {}

    # 1) 簇 → 人物
    for cid, nm in names_map.items():
        nm = (nm or '').strip()
        if not nm or cid not in clusters:
            continue
        fs = [f for f in clusters[cid]['files'] if f not in set(exclude.get(cid, []))]
        cur = person_files.setdefault(nm, [])
        for f in fs:
            if f not in cur:
                cur.append(f)
        names.setdefault(nm, {'clusters': [], 'files': [], 'exclude': []})
        if cid not in names[nm]['clusters']:
            names[nm]['clusters'].append(cid)
        names[nm]['files'] = [f for f in names[nm].get('files', [])
                              if f not in set(exclude.get(cid, []))]

    print('命名：')
    for nm, fs in person_files.items():
        print('  %-6s %3d 张' % (nm, len(fs)))

    # 2) 修失效簇号：names_k 里若还留着两位数旧编号，按文件重叠映射回当前簇
    from collections import Counter
    file2c = {}
    for cid, c in clusters.items():
        for f in c['files']:
            file2c.setdefault(f, cid)
    fixed = 0
    for nm, v in names.items():
        my = set(person_files.get(nm, []))
        cnt = Counter(file2c.get(f) for f in my if f in file2c)
        keep = []
        for cid in v.get('clusters', []):
            if cid in clusters:
                keep.append(cid)
                continue
            best = cnt.most_common(1)[0][0] if cnt else None
            if best and best not in keep:
                keep.append(best)
                fixed += 1
                print('  修簇号 %s.%s → %s' % (nm, cid, best))
        v['clusters'] = keep
    if fixed:
        print('共修 %d 个失效簇号' % fixed)

    print('\n剔除：%d 张' % sum(len(v) for v in exclude.values()))
    if a.dry:
        print('（--dry，未写入）')
        return

    bak = NAMES + '.bak-' + time.strftime('%Y%m%d-%H%M%S')
    shutil.copy2(NAMES, bak)
    json.dump(names, open(NAMES, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(person_files, open(FILES, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\n已写入（备份 %s）' % bak)
    print('下一步：python tools/util/build_review_html.py')


if __name__ == '__main__':
    main()
