# -*- coding: utf-8 -*-
"""修复 build_viewer.py 的 main()：补回被误删的 names 键，并加入「无簇人物」。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\build_viewer.py'
s = io.open(P, encoding='utf-8').read()
i = s.find('TEMPLATE = r"""')
tpl = s[i:]

HEAD = '''# -*- coding: utf-8 -*-
"""生成 chars/人物核对.html —— 本地交互式核对页（单文件、无依赖、离线可用）。

图片处理：构建时把人头裁图去掉黑边、缩到 420px，存到 chars/temp/thumbs/，
页面里只引用这些缩略图（避免 CSS 变换在不同图上失效）。

数据来源：
  data/person_graph3.json   人物簇（有 pid 的人）
  data/user_names.json      人工确认（pids / extra_members / exclude / note）
  data/rule_<名>.json       规则筛人的命中（无簇的人物靠这个出图）
  data/named_<名>.json      全书扫描命中
  data/final_persons.json   页表与证据页
  data/person_desc_edits.json  人工改写的描述

用法：
  python tools/util/build_viewer.py
然后双击 chars/人物核对.html
"""
import hashlib
import io
import json
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

OUT = os.path.join('chars', '人物核对.html')
THUMBS = os.path.join('chars', 'temp', 'thumbs')
MAXN = 420


def load(p, default):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else default


def content_box(im, thr=16):
    g = im.convert('L')
    m = g.point(lambda v: 255 if v > thr else 0)
    bb = m.getbbox()
    if not bb:
        return (0, 0, im.size[0], im.size[1])
    pad = 3
    return (max(0, bb[0] - pad), max(0, bb[1] - pad),
            min(im.size[0], bb[2] + pad), min(im.size[1], bb[3] + pad))


def thumb(rel):
    """返回相对 chars/ 的缩略图路径；不存在则生成。"""
    src = os.path.join(ROOT, rel)
    if not os.path.exists(src):
        return None
    os.makedirs(THUMBS, exist_ok=True)
    name = hashlib.md5(rel.encode()).hexdigest()[:16] + '.jpg'
    dst = os.path.join(THUMBS, name)
    if not os.path.exists(dst):
        im = Image.open(src).convert('RGB')
        im = im.crop(content_box(im))
        im.thumbnail((MAXN, MAXN), Image.LANCZOS)
        im.save(dst, quality=88)
    return 'temp/thumbs/' + name


def collect_hits(name):
    """无簇人物：从 rule_/named_ 里取命中图与页。"""
    imgs, pages, desc = [], [], ''
    for pat in ('data/rule_%s.json' % name, 'data/named_%s.json' % name):
        d = load(pat, None)
        if not d:
            continue
        for h in d.get('hits') or []:
            f = h.get('file') if isinstance(h, dict) else None
            if f and f not in imgs:
                imgs.append(f)
            if not desc and isinstance(h, dict) and h.get('desc'):
                desc = h['desc']
        pages += d.get('pages') or []
    return imgs, sorted(set(pages)), desc


def main():
    graph = load('data/person_graph3.json', {'persons': []})
    names = load('data/user_names.json', {})
    final = {x['name']: x for x in load('data/final_persons.json', [])}
    edits = load('data/person_desc_edits.json', {})

    pid_to_name = {}
    for name, v in names.items():
        for p in v.get('pids', []):
            pid_to_name[p] = name

    persons = []
    n_img = 0
    for c in graph['persons']:
        pid = c['id']
        rep = thumb(c['rep']) if c.get('rep') else None
        mem = []
        for m in c.get('members', []):
            t = thumb(m)
            if t:
                mem.append(t)
                n_img += 1
        if rep:
            n_img += 1
        persons.append({
            'id': pid,
            'name': pid_to_name.get(pid, ''),
            'hair': c.get('hair', ''),
            'style': c.get('style', ''),
            'desc': (edits.get('clusters', {}) or {}).get(pid) or c.get('rep_desc', ''),
            'rep': rep or '',
            'members': mem,
            'pages': c.get('pages', []),
            'chapters': c.get('chapters', []),
            'source': 'cluster',
        })

    # 无簇人物（靠规则筛人 / 台词锚点认定，比如玄离、郑先生）
    for name, v in names.items():
        if v.get('pids'):
            continue
        imgs, pages, rdesc = collect_hits(name)
        for e in v.get('extra_members', []):
            if e not in imgs:
                imgs.append(e)
        mem = [t for t in (thumb(m) for m in imgs) if t]
        n_img += len(mem)
        if not pages and name in final:
            pages = final[name].get('pages', [])
        desc = (edits.get('persons', {}) or {}).get(name) or \\
            (edits.get('clusters', {}) or {}).get('NOCLUSTER_' + name) or rdesc
        persons.append({
            'id': 'NOCLUSTER_' + name,
            'name': name,
            'hair': '',
            'style': '',
            'desc': desc,
            'rep': mem[0] if mem else '',
            'members': mem,
            'pages': pages,
            'chapters': sorted({str(p) for p in pages})[:0],
            'source': 'nocluster',
        })

    payload = {
        'persons': persons,
        'names': {k: {'pids': v.get('pids', []),
                      'exclude': v.get('exclude', []),
                      'extra': v.get('extra_members', []),
                      'note': v.get('note', ''),
                      'desc': (edits.get('persons', {}) or {}).get(k, '')}
                  for k, v in names.items()},
        'final': {k: {'pages': v.get('pages', []), 'evidence': v.get('evidence', [])}
                  for k, v in final.items()},
        'built_at': os.popen('echo %DATE% %TIME%').read().strip(),
    }

    html = TEMPLATE.replace('__DATA__', json.dumps(payload, ensure_ascii=False))
    io.open(OUT, 'w', encoding='utf-8').write(html)
    n_nc = sum(1 for p in persons if p['source'] == 'nocluster')
    print('生成 %s（%.1f KB，%d 簇 + %d 无簇人物，%d 已命名，缩略图 %d 张）' % (
        OUT, os.path.getsize(OUT) / 1024, len(persons) - n_nc, n_nc,
        len(names), n_img))


'''

io.open(P, 'w', encoding='utf-8').write(HEAD + tpl)
print('重写完成，%d 字节' % (len(HEAD) + len(tpl)))
