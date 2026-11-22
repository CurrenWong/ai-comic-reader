# -*- coding: utf-8 -*-
"""合并两次扫描结果，出最终人物页表 + 拼图。"""
import json
import os
import sys

from PIL import Image, ImageDraw


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))

GRAPH = os.path.join(ROOT, 'data', 'person_graph3.json')
PAIRS = [('老君', ['named_老君.json', 'named_老君_b.json']),
         ('清凝', ['named_清凝.json']),
         ('无限', ['named_无限.json']),
         ('玄离', ['named_玄离.json']),
         ('郑先生', [])]


def main():
    os.makedirs(os.path.join(ROOT, 'chars', 'img'), exist_ok=True)
    report = []
    for name, files in PAIRS:
        hits = {}
        for f in files:
            p = os.path.join(ROOT, 'data', f)
            if not os.path.exists(p):
                continue
            d = json.load(open(p, encoding='utf-8'))
            for h in d.get('hits') or []:
                # 同页多格保留得分高的
                k = (h['page'], h['panel'])
                if k not in hits or h['votes'] > hits[k]['votes']:
                    hits[k] = h
        # 人工拆簇后单独归入的头（extra_members）
        UNP0 = os.path.join(ROOT, 'data', 'user_names.json')
        if os.path.exists(UNP0):
            un0 = json.load(open(UNP0, encoding='utf-8'))
            extra = un0.get(name, {}).get('extra_members') or []
            if extra:
                hp = {}
                for line in open(os.path.join(ROOT, 'data', 'heads.jsonl'), encoding='utf-8'):
                    rr = json.loads(line)
                    for hh in rr['heads']:
                        hp[hh['file']] = rr['page']
                for f in extra:
                    pg = hp.get(f)
                    if pg:
                        hits.setdefault((pg, 'x'), {'page': pg, 'panel': 'x', 'file': f,
                                                    'votes': 1, 'basis': 'manual_split'})
                pages = sorted({k[0] for k in hits})

        # 兜底：直接把人工指认的 pid 的页并进来（郑先生这类没有扫描产物的）
        UNP = os.path.join(ROOT, 'data', 'user_names.json')
        if os.path.exists(UNP):
            un = json.load(open(UNP, encoding='utf-8'))
            gp = json.load(open(GRAPH, encoding='utf-8'))
            gby = {x['id']: x for x in gp['persons']}
            for pid in (un.get(name, {}).get('pids') or []):
                if pid in gby:
                    for pg in gby[pid]['pages']:
                        hits.setdefault((pg, 'x'), {'page': pg, 'panel': 'x',
                                                    'file': gby[pid]['rep'],
                                                    'votes': 1, 'basis': 'pid'})
        pages = sorted({k[0] for k in hits})
        # 描述规则命中（s9g 产物）—— 必须在取页号之前并入
        rp = os.path.join(ROOT, 'data', 'rule_%s.json' % name)
        if os.path.exists(rp):
            rd = json.load(open(rp, encoding='utf-8'))
            for h in rd.get('hits') or []:
                k = (h['page'], h['panel'])
                hits.setdefault(k, {'page': h['page'], 'panel': h['panel'],
                                    'file': h['file'], 'votes': 2, 'basis': 'desc_rule'})
            # 人工拆簇后单独归入的头（extra_members）
        UNP0 = os.path.join(ROOT, 'data', 'user_names.json')
        if os.path.exists(UNP0):
            un0 = json.load(open(UNP0, encoding='utf-8'))
            extra = un0.get(name, {}).get('extra_members') or []
            if extra:
                hp = {}
                for line in open(os.path.join(ROOT, 'data', 'heads.jsonl'), encoding='utf-8'):
                    rr = json.loads(line)
                    for hh in rr['heads']:
                        hp[hh['file']] = rr['page']
                for f in extra:
                    pg = hp.get(f)
                    if pg:
                        hits.setdefault((pg, 'x'), {'page': pg, 'panel': 'x', 'file': f,
                                                    'votes': 1, 'basis': 'manual_split'})
                pages = sorted({k[0] for k in hits})

        # 兜底：直接把人工指认的 pid 的页并进来（郑先生这类没有扫描产物的）
        UNP = os.path.join(ROOT, 'data', 'user_names.json')
        if os.path.exists(UNP):
            un = json.load(open(UNP, encoding='utf-8'))
            gp = json.load(open(GRAPH, encoding='utf-8'))
            gby = {x['id']: x for x in gp['persons']}
            for pid in (un.get(name, {}).get('pids') or []):
                if pid in gby:
                    for pg in gby[pid]['pages']:
                        hits.setdefault((pg, 'x'), {'page': pg, 'panel': 'x',
                                                    'file': gby[pid]['rep'],
                                                    'votes': 1, 'basis': 'pid'})
        pages = sorted({k[0] for k in hits})

        # 台词证据页
        hn = json.load(open(os.path.join(ROOT, 'data', 'head_names.json'), encoding='utf-8'))
        alias = {'李清凝': '清凝'}
        ev = sorted({v['page'] for v in hn.values() if alias.get(v['name'], v['name']) == name})
        allp = sorted(set(pages) | set(ev))
        report.append({'name': name, 'pages': allp, 'scan': pages, 'evidence': ev,
                       'n_hits': len(hits)})
        print('%s：扫描 %d 页 + 证据 %d 页 → 合计 %d 页' % (name, len(pages), len(ev), len(allp)))
        print('   ', allp)

        # 拼图
        items = sorted(hits.values(), key=lambda h: h['page'])[:24]
        cols, cw, chh = 6, 165, 185
        rows = max(1, (len(items) + cols - 1) // cols)
        sheet = Image.new('RGB', (cols * cw + 10, rows * (chh + 20) + 10), (252, 251, 248))
        dr = ImageDraw.Draw(sheet)
        for i, h in enumerate(items):
            x, y = 6 + (i % cols) * cw, 6 + (i // cols) * (chh + 20)
            fp = os.path.join(ROOT, h['file'])
            if os.path.exists(fp):
                im = Image.open(fp).convert('RGB')
                im.thumbnail((cw - 8, chh - 6))
                sheet.paste(im, (x, y))
            dr.text((x + 2, y + chh), 'p%d' % h['page'], fill=(30, 30, 30))
        out = os.path.join(ROOT, 'chars', 'img', 'final_%s.jpg' % name)
        sheet.save(out, quality=90)
        print('   ->', out, sheet.size)

    json.dump(report, open(os.path.join(ROOT, 'data', 'final_persons.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)


if __name__ == '__main__':
    sys.exit(main())
