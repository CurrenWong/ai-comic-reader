# -*- coding: utf-8 -*-
"""S1 拆包与归一化。

EPUB → pages/v{vol}/ch{NN}-{title}/p{dd}.jpg + data/index.json
只做结构性搬运，不做任何识别；可重复执行（幂等）。
"""
import hashlib
import json
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile
from io import BytesIO

from PIL import Image


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

SRC = os.path.join(ROOT, 'src', 'book.epub')
PAGES = os.path.join(ROOT, 'pages')
DATA = os.path.join(ROOT, 'data')

NS = {'opf': 'http://www.idpf.org/2007/opf',
      'ncx': 'http://www.daisy.org/z3986/2005/ncx/',
      'c': 'urn:oasis:names:tc:opendocument:xmlns:container'}


def norm(p, base=''):
    return os.path.normpath(os.path.join(base, p)).replace('\\', '/')


def slug(s):
    s = re.sub(r'[\s　]+', '', s)
    s = re.sub(r'[\\/:*?"<>|]', '_', s)
    return s[:24]


def main():
    z = zipfile.ZipFile(SRC)
    names = set(z.namelist())

    # container → opf
    cont = ET.fromstring(z.read('META-INF/container.xml'))
    opf_path = cont.find('.//c:rootfile', NS).get('full-path')
    opf = ET.fromstring(z.read(opf_path))
    base = os.path.dirname(opf_path)

    manifest = {}
    for it in opf.find('opf:manifest', NS):
        manifest[it.get('id')] = norm(it.get('href'), base)
    spine = [manifest[r.get('idref')] for r in opf.find('opf:spine', NS)]

    # ncx 标题（仅用于校对）
    titles = []
    ncx = [v for k, v in manifest.items() if v.endswith('.ncx')]
    if ncx:
        nx = ET.fromstring(z.read(ncx[0]))
        for np_ in nx.findall('.//ncx:navPoint', NS):
            t = np_.find('ncx:navLabel/ncx:text', NS)
            titles.append(t.text.strip() if t is not None else '')

    os.makedirs(DATA, exist_ok=True)
    if os.path.isdir(PAGES):
        shutil.rmtree(PAGES)
    os.makedirs(PAGES)

    entries = []
    vol = 1
    ch_idx = 0
    ch_title = 'front'
    gp = 0
    vol_re = re.compile(r'^蓝溪镇[.．]\s*(\d+)$')

    for html in spine:
        if html not in names:
            continue
        raw = z.read(html).decode('utf-8', 'ignore')
        h = re.search(r'<h2[^>]*>(.*?)</h2>', raw, re.S)
        h = re.sub(r'<[^>]+>', '', h.group(1)).strip() if h else ''
        # 卷首页的标签在 <h1 title="蓝溪镇.N"> 属性里
        vm = re.search(r'title="蓝溪镇[.．]\s*(\d+)"', raw)
        imgs = re.findall(r'<img[^>]+src="([^"]+)"', raw)

        if vm:
            vol = int(vm.group(1))
            ch_idx = 0
            ch_title = 'vol%02d_cover' % vol
        elif not imgs:
            continue
        elif h:
            ch_idx += 1
            ch_title = h
        cdir = os.path.join(PAGES, 'v%d' % vol, 'ch%03d-%s' % (ch_idx, slug(ch_title)))
        os.makedirs(cdir, exist_ok=True)

        for k, s in enumerate(imgs, 1):
            p = norm(s, os.path.dirname(html))
            if p not in names:
                print('  ! missing', p)
                continue
            data = z.read(p)
            im = Image.open(BytesIO(data))
            w, hh = im.size
            gp += 1
            out = os.path.join(cdir, 'p%04d.jpg' % k)
            with open(out, 'wb') as f:
                f.write(data)
            entries.append({
                'page': gp,
                'vol': vol,
                'chapter': ch_title,
                'chapter_index': ch_idx,
                'local_page': k,
                'file': os.path.relpath(out, ROOT).replace('\\', '/'),
                'src': p,
                'size': [w, hh],
                'bytes': len(data),
                'sha1': hashlib.sha1(data).hexdigest()[:16],
            })

    idx = {
        'book': '蓝溪镇（共4册）',
        'source': 'src/book.epub',
        'volumes': max(e['vol'] for e in entries),
        'chapters': len({(e['vol'], e['chapter_index'], e['chapter']) for e in entries}),
        'pages': len(entries),
        'toc_labels': titles,
        'entries': entries,
    }
    with open(os.path.join(DATA, 'index.json'), 'w', encoding='utf-8') as f:
        json.dump(idx, f, ensure_ascii=False, indent=1)

    print('pages   :', idx['pages'])
    print('volumes :', idx['volumes'])
    print('chapters:', idx['chapters'])
    print('avg KB  : %.1f' % (sum(e['bytes'] for e in entries) / len(entries) / 1024))
    from collections import Counter
    c = Counter(e['vol'] for e in entries)
    print('per vol :', dict(sorted(c.items())))
    print('index   : data/index.json')


if __name__ == '__main__':
    sys.exit(main())
