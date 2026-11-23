# -*- coding: utf-8 -*-
"""仓库清理：
  1. 真值表改为只用 heads_v4（那 6 张无 v4 对应的单列登记，不纳入）
  2. 旧头图目录 / gallery / thumbs / sheets → _trash/
  3. data/tmp 里的中间产物 → _trash/（保留 heads_full.jsonl 与 emb_*）
  4. 过期 HTML：chars 下的核对页直接删（git 有历史）
  5. tools/util 只留当前在用的脚本，其余删（git 有历史）
输出：_trash/MANIFEST.txt
"""
import io
import json
import os
import shutil
import time

os.chdir(r'D:\Project\AI_comic_reader')
TRASH = '_trash'
os.makedirs(TRASH, exist_ok=True)
log = []


def mv(src, note=''):
    """移动到 _trash（保持相对层级）。"""
    if not os.path.exists(src):
        return 0
    dst = os.path.join(TRASH, src.replace('/', '__'))
    if os.path.exists(dst):
        dst += '-' + str(int(time.time()))
    shutil.move(src, dst)
    sz = 0
    if os.path.isdir(dst):
        for root, _, fs in os.walk(dst):
            for f in fs:
                try:
                    sz += os.path.getsize(os.path.join(root, f))
                except Exception:
                    pass
    else:
        sz = os.path.getsize(dst)
    log.append('MOVE %-46s %7.1f MB  %s' % (src, sz / 1024 / 1024, note))
    return sz


def rm(path, note=''):
    if not os.path.exists(path):
        return
    if os.path.isdir(path):
        sz = sum(os.path.getsize(os.path.join(r, f))
                 for r, _, fs in os.walk(path) for f in fs)
        try:
            shutil.rmtree(path)
        except Exception as e:
            log.append('SKIP %s（%s）' % (path, e.__class__.__name__))
            return
    else:
        sz = os.path.getsize(path)
        try:
            os.remove(path)
        except Exception as e:
            log.append('SKIP %s（%s）' % (path, e.__class__.__name__))
            return
    log.append('DEL  %-46s %7.1f MB  %s' % (path, sz / 1024 / 1024, note))


# ---------- 1. 真值表只用 heads_v4 ----------
PEOPLE = ['清凝', '老君', '无限', '玄离']
final = json.load(open('data/truth_final.json', encoding='utf-8'))
kept, dropped = [], []
for e in final['person']['无限']['entries']:
    if e['file'].startswith('chars/temp/heads_v4/') or e['file'].startswith('data/refs/'):
        kept.append(e)
    else:
        dropped.append(e)
final['person']['无限']['entries'] = kept
final['person']['无限']['files'] = [e['file'] for e in kept]
final['person']['无限']['n'] = len(kept)
pg = sorted({e['page'] for e in kept if e['page']})
final['person']['无限']['pages'] = pg
final['person']['无限']['page_count'] = len(pg)
final['total'] = sum(final['person'][p]['n'] for p in PEOPLE)
final['dropped_no_v4'] = [{'file': e['file'], 'page': e['page'],
                           'reason': 'heads_v4 无对应，按「用 headv4」不纳入'}
                          for e in dropped]
final['note'] = ('唯一真值表（只用 heads_v4）：清凝/老君/玄离 各 10 张（用户确认图）'
                 '＋ 无限 %d 张（用户点名 heads_v4 14 张 + 上传参考图 4 张）。'
                 '另有 %d 张用户点名图仅存在于旧目录 chars/heads，已单列 dropped_no_v4。'
                 % (len(kept), len(dropped)))
json.dump(final, open('data/truth_final.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
log.append('UPDATE data/truth_final.json：无限 %d 条（剔除仅旧版的 %d 条）'
           % (len(kept), len(dropped)))

# ---------- 2. 旧头图目录 ----------
for d, note in [('chars/heads', '旧版整格/头图，已被 heads_v4 取代'),
                ('chars/temp/heads_new', '试版'),
                ('chars/temp/heads_pB', '试版'),
                ('chars/temp/heads_v2', '试版'),
                ('chars/temp/heads_v3', '试版'),
                ('chars/temp/thumbs', '探索用缩略图'),
                ('chars/temp/sheets', '探索用拼图'),
                ('chars/gallery', 'step19 旧图鉴（基于已作废的人物图）')]:
    mv(d, note)

# ---------- 3. data/tmp 中间产物 ----------
KEEP_FILES = {'heads_full.jsonl'}
KEEP_PRE = ('emb_clipvitbasepatch32', 'emb_dinov2small', 'emb_siglipbasepatc16224',
            'emb_siglipbasepatch16224', 'emb_extra_')
moved = 0
for f in sorted(os.listdir('data/tmp')):
    p = os.path.join('data/tmp', f)
    if os.path.isfile(p):
        if f in KEEP_FILES or f.startswith(KEEP_PRE):
            continue
        try:
            os.remove(p)
            moved += 1
        except Exception as e:
            log.append('SKIP data/tmp/%s（%s）' % (f, e.__class__.__name__))
    else:
        mv(p, 'data/tmp 中间产物目录')
log.append('DEL  data/tmp 零散中间文件 %d 个' % moved)

# ---------- 4. 过期 HTML ----------
for f in ['chars/人物核对.html', 'chars/人物核对台.html', 'chars/剔除核对页.html',
          'chars/待命名候选.html']:
    rm(f, '过期核对页（对象已作废）')

# ---------- 5. tools/util 只留当前脚本 ----------
CUR = {'make_truth_final.py', 'render_truth_final.py', 'render_truth_md.py',
       'verify_siglip.py', 'embed_extra.py', 'four_people_img.py', 'emb_report.py'}
n = 0
for f in sorted(os.listdir('tools/util')):
    if f.endswith('.py') and f not in CUR:
        rm(os.path.join('tools/util', f), '旧流程脚本')
        n += 1
log.append('DEL  tools/util 旧脚本 %d 个（保留 %d 个）' % (n, len(CUR)))

with io.open(os.path.join(TRASH, 'MANIFEST.txt'), 'a', encoding='utf-8') as fh:
    fh.write('\n===== 清理 %s =====\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    for line in log:
        fh.write(line + '\n')

print('\n'.join(log))
print('\n_trash 体积：%.1f MB' % (sum(
    os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(TRASH) for f in fs
) / 1024 / 1024))
