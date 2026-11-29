# -*- coding: utf-8 -*-
"""把用户上传的人物卡拿去和全库画格做原图匹配：判断它是不是漫画原格/原页。
① 遍历 panels.jsonl 裁画格 → SigLIP-B 批量编码 → 存矩阵
② 卡（整卡 + 头部裁剪）与全部画格求相似度 → 报 top20
"""
import io
import json
import os
import sys

import numpy as np
import torch
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)
try:
    import stub_torchaudio  # noqa
except Exception:
    pass
from transformers import AutoProcessor, SiglipModel  # noqa

REF = (sys.argv[1] if len(sys.argv) > 1 else '')
if REF and not os.path.exists(REF):
    raise SystemExit('用法：python tools/util/panel_match.py [参考图路径]\n'
                     '（把参考图与全库 4274 个画格做原图匹配，自检它是不是本库画格：\n'
                     ' 若 >0.95 说明是原格，能定位；只有 ~0.88 说明是域外 promo 图，\n'
                     ' 检索结果不可自证。还需要头像裁剪时见 tools/util/ref_search.py）\n'
                     ' 不传参考图 = 只做「全库画格编码」这一步，结果存 data/tmp/panel_emb_siglip.*）')
if REF:
    print('参考图：%s' % REF)
OUT_NPY = 'data/tmp/panel_emb_siglip.npy'
OUT_JSN = 'data/tmp/panel_emb_siglip.json'

pages = [json.loads(l) for l in io.open('data/panels.jsonl', encoding='utf-8')]
panels = [dict(p, file=r['file'], page=r['page'], chapter=r.get('chapter', ''))
          for r in pages for p in r['panels']]
print('页 %d，画格 %d' % (len(pages), len(panels)))

if os.path.exists(OUT_NPY) and os.path.exists(OUT_JSN):
    E = np.load(OUT_NPY)
    files = json.load(io.open(OUT_JSN, encoding='utf-8'))
    print('复用已存矩阵 %s' % (E.shape,))
else:
    model = SiglipModel.from_pretrained('google/siglip-base-patch16-224').eval()
    proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
    cache = {}
    vecs, files = [], []
    batch, keys = [], []

    def flush():
        global batch, keys
        if not batch:
            return
        inp = proc(images=batch, return_tensors='pt')
        with torch.no_grad():
            v = model.get_image_features(**inp)
            if not torch.is_tensor(v):
                v = v.pooler_output
            v = (v / v.norm(dim=-1, keepdim=True)).numpy().astype('float32')
        vecs.extend(v)
        files.extend(keys)
        batch, keys = [], []

    for k, p in enumerate(panels):
        fp = p['file']
        if fp not in cache:
            try:
                cache[fp] = Image.open(fp).convert('RGB')
            except Exception:
                cache[fp] = None
        im = cache[fp]
        if im is None:
            continue
        W, H = im.size
        x, y, w, h = p['bbox']
        box = (int(x / 1000 * W), int(y / 1000 * H),
               int((x + w) / 1000 * W), int((y + h) / 1000 * H))
        if box[2] - box[0] < 30 or box[3] - box[1] < 30:
            continue
        batch.append(im.crop(box))
        keys.append('%s|p%s#%s' % (fp, p.get('page'), p.get('id')))
        if len(batch) >= 64:
            flush()
        if k % 1000 == 0:
            print('  %d/%d' % (k, len(panels)))
    flush()
    E = np.array(vecs)
    np.save(OUT_NPY, E)
    json.dump(files, io.open(OUT_JSN, 'w', encoding='utf-8'), ensure_ascii=False)
    print('编码完成 %s' % (E.shape,))

# 匹配（没给参考图就只做编码那一步）
if not REF:
    print('\n未给参考图：已完成全库画格编码，跳过匹配。'
          '要匹配请传参：python tools/util/panel_match.py <参考图路径>')
    raise SystemExit(0)

proc = AutoProcessor.from_pretrained('google/siglip-base-patch16-224')
model = SiglipModel.from_pretrained('google/siglip-base-patch16-224').eval()
card = Image.open(REF).convert('RGB')
crops = {'整卡': card}
# 有头部裁剪就用（ref_search.py 会生成；被清理过就只用整卡）
for nm, p in [('头部裁剪', 'data/tmp/ref_crops/best_head.jpg'),
              ('VLM框', 'data/tmp/ref_crops/head_ref.jpg')]:
    if os.path.exists(p):
        crops[nm] = Image.open(p).convert('RGB')
print('匹配用图：%s' % list(crops))
for nm, img in crops.items():
    inp = proc(images=[img], return_tensors='pt')
    with torch.no_grad():
        v = model.get_image_features(**inp)
        if not torch.is_tensor(v):
            v = v.pooler_output
        v = (v / v.norm(dim=-1, keepdim=True)).numpy()[0]
    S = E @ v
    o = np.argsort(-S)
    print('\n=== 用「%s」在 %d 个画格里做原图匹配 ===' % (nm, len(E)))
    for i in o[:12]:
        print('  %.3f  %s' % (S[i], files[i]))
