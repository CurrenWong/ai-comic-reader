# -*- coding: utf-8 -*-
"""给每个待命名簇生成「结构化属性表」：一次 VLM 调用问出固定字段。

每簇取最多 4 张代表图拼成编号网格，让模型按固定字段描述（发色/瞳色/发型/
头饰/耳形/配饰/特征），输出结构化属性，便于人工命名与规则匹配。
"""
import argparse
import concurrent.futures as cf
import io
import json
import os
import re
import sys
import threading

from PIL import Image, ImageDraw, ImageFont

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
import vlm  # noqa: E402

LOCK = threading.Lock()
OUT = 'data/tmp/cluster_attrs.json'

PROMPT = """图1是漫画人物的头像拼图，每格一个头像，带编号（1开始，可能有重复的同一人物）。

请为每个编号输出结构化属性，字段固定：

{"items":[{"i":1,"hair":"发色+发型","eyes":"瞳色","wear":"头饰/绑带/帽子/头巾（没有就写无）",
"ears":"耳形（普通/尖耳/兽耳）","acc":"显著配饰（耳环/项链/红绳/眼镜等，没有就写无）",
"mark":"面部特征（疤痕/痣/胡须等，没有就写无）","summary":"一句话概括"}]}

规则：只输出 JSON；每个编号都要有；描述用中文，不超过 20 字；看不清的字段写"不清"。"""


def grid(files, key):
    CELL = 200
    imgs = []
    for f in files:
        im = Image.open(f).convert('RGB')
        im.thumbnail((CELL - 8, CELL - 8))
        imgs.append(im)
    sheet = Image.new('RGB', (CELL * len(imgs), CELL), (250, 250, 250))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 28)
    except Exception:
        font = ImageFont.load_default()
    for i, im in enumerate(imgs, 1):
        sheet.paste(im, ((i - 1) * CELL + 4, 4))
        d.text(((i - 1) * CELL + 8, 6), str(i), fill=(220, 30, 30), font=font)
    p = os.path.join('data', 'tmp', 'attr_%s.jpg' % key)
    sheet.save(p, quality=92)
    return p


def work(c):
    files = c['files'][:4]
    if not files:
        return None
    gp = grid(files, c['id'])
    txt, _ = vlm.ask_img(gp, PROMPT, max_tokens=1500, temperature=0.02, json_only=True)
    m = re.search(r'\{.*\}', txt, re.S)
    data = {}
    if m:
        try:
            data = json.loads(m.group(0))
        except Exception:
            try:
                from json_repair import repair_json
                v = repair_json(m.group(0), return_objects=True)
                data = v if isinstance(v, dict) else {}
            except Exception:
                data = {}
    items = {}
    for it in data.get('items') or []:
        try:
            items[int(it.get('i'))] = {k: (it.get(k) or '') for k in
                                       ('hair', 'eyes', 'wear', 'ears', 'acc', 'mark', 'summary')}
        except Exception:
            pass
    return {'id': c['id'], 'n': c['n'], 'pages': c['pages'],
            'sample_files': files, 'attrs': items, 'raw': txt[:300]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--min', type=int, default=6)
    a = ap.parse_args()

    clusters = json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))
    pf = json.load(open('data/names_k_files.json', encoding='utf-8'))
    named = {f for fs in pf.values() for f in fs}
    todo = []
    for c in clusters:
        if c['n'] < a.min:
            continue
        fs = [f for f in c['files'] if f not in named]
        if len(fs) < a.min:
            continue
        c = dict(c)
        c['files'] = fs
        todo.append(c)
    print('待处理簇 %d 个' % len(todo), flush=True)

    os.makedirs('data/tmp', exist_ok=True)
    out = {}
    if os.path.exists(OUT):
        out = json.load(open(OUT, encoding='utf-8'))
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for i, r in enumerate(ex.map(work, todo), 1):
            if not r:
                continue
            with LOCK:
                out[r['id']] = r
                json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            if i % 10 == 0:
                print('  %d/%d' % (i, len(todo)), flush=True)
    print('完成 %d 簇 -> %s' % (len(out), OUT))


if __name__ == '__main__':
    main()
