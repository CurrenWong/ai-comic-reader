# -*- coding: utf-8 -*-
"""v5 最终打包：完整版本说明 + 逐条校验 + 关键页导出。"""
import datetime
import hashlib
import os
import shutil
import zipfile

ART = os.path.dirname(os.path.abspath(__file__))  # 脚本所在目录
P = os.path.join(ART, 'pages')


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


for f in [x for x in os.listdir(ART) if x.endswith('.zip')]:
    os.remove(os.path.join(ART, f))

pngs = sorted(f for f in os.listdir(P) if f.endswith('.png') and not f.startswith('_'))
jpgs = sorted(f for f in os.listdir(P) if f.endswith('.jpg') and not f.startswith('_'))
stamp = datetime.datetime.now().strftime('%H时%M分')

readme = """漫画解读 · 五页实跑报告 —— 长图说明
================================================
版本：v5（六层版 · 含向量化与三票制 · 五页样张）
生成时间：%s
图片：%d 张 1080 宽竖版长图（另有同内容 JPG 版）

【一秒钟确认是最新版】看这四处：
1. 封面底部橙字：版本 v5（六层版 · 含向量化与三票制 · 五页样张）
2. 第 3 页（流水线）标题「六层：A 负责切格子，B~F 负责读格子」，页内有「完整方法要跑多少」表
3. 第 9 页「头图怎么变成向量」、第 10 页「为什么要三个模型一起投票」
4. 第 15~19 页：五页样张各占一页

【全书与调用量口径（v4 起写明，v5 沿用）】
· 全书 1028 页 / 102 章
· A 层分格＝视觉 qwen3-vl-plus，每页 1 次 → 1028 次
· B 层台词＝本地 OCR 引擎（CPU 约 5.5 秒/页，全书约 94 分钟）
· C 层联合判定＝视觉 qwen3-vl-plus，每页 1 次 → 1028 次
· D 层身份＝本地嵌入 SigLIP-B/16-224(768维) + CLIP ViT-B/32(512维) + DINOv2-small(384维)
· E 层叙事＝文本 qwen-plus，每 5 页合 1 次 → 约 206 次
· F 层校验＝规则判断，不跑模型
· 完整方法每页至少 2 次视觉调用，全书 ≈2300 次；这五页本次只跑了 6 次（C 5 + E 1）

【v5 新增（相对 v4）】
1. 新增「头图怎么变成向量」：编码四步（缩放 224 → 过模型 → L2 归一化 → 存盘）、
   三模型维度与编码后文件（10.1 / 6.7 / 5.0 MB）、为什么要 PCA 白化、
   为什么不用分类器（加角色零成本 / 能给相似度 / 一次编码反复用），
   并诚实标注这三个都不是人脸识别模型
2. 新增「为什么要三个模型一起投票」+ 新配图：单模型留一判对率按角色拆开
   （SigLIP 92.2%% / CLIP 87.9%% / DINOv2 80.1%%，DINOv2 在玄离上崩到 47.8%%）、
   三种口径自检（84.9%% / 85.8%% / 90.8%%）、AUC（0.932 / 0.970 / 0.976）、
   以及"集成救不了老君↔无限"的诚实说明
3. 五页样张全部放上（原来只有 p0048 一张），每页一张图 + 场景 / 认出人数 / 关键台词
4. 章节重排为 %d 节，角标全部更新

【文件清单与 sha256】
%s
""" % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), len(pngs), len(pngs),
       '\n'.join('  %-24s %s' % (f, sha(os.path.join(P, f))[:40]) for f in pngs))

made = []
for tag, files in [('PNG', pngs), ('JPG', jpgs)]:
    zp = os.path.join(ART, '漫画解读_五页实跑_v5_%s_%s.zip' % (tag, stamp))
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr('00_版本说明.txt', readme)
        for f in files:
            z.write(os.path.join(P, f), f)
    made.append((tag, zp))
    print('已打包 %s：%.2f MB' % (os.path.basename(zp), os.path.getsize(zp) / 1048576))

print('\n=== 校验 ===')
for tag, zp in made:
    ext = '.png' if tag == 'PNG' else '.jpg'
    with zipfile.ZipFile(zp) as z:
        imgs = [n for n in z.namelist() if n.endswith(ext)]
        bad = [n for n in imgs if sha(os.path.join(P, n))
               != hashlib.sha256(z.read(n)).hexdigest()]
        rd = z.read('00_版本说明.txt').decode('utf-8')
    print('   %s：图 %d 张，不相符 %d 个 %s ｜ 说明含 v5=%s / 向量化=%s / 三票制=%s'
          % (tag, len(imgs), len(bad), '✅' if not bad else '❌',
             '版本：v5' in rd, '头图怎么变成向量' in rd, '三个模型一起投票' in rd))

print('\n=== 关键页导出（单发用）===')
for src, dst in [('00_cover.png', '关键页_1_封面_v5.png'),
                 ('02_pipeline.png', '关键页_2_流水线.png'),
                 ('07b_embedding.png', '关键页_3_头图怎么变成向量.png'),
                 ('07c_ensemble.png', '关键页_4_为什么三个模型投票.png')]:
    s = os.path.join(P, src)
    if os.path.exists(s):
        shutil.copy2(s, os.path.join(ART, dst))
        print('   %s（%s）' % (dst, src))
