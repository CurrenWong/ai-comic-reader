# -*- coding: utf-8 -*-
"""v5：重渲染 24 节 + 打包（带时间戳）+ 校验 + 清单页旧包。"""
import datetime
import hashlib
import os
import sys
import subprocess
import zipfile

ART = os.path.dirname(os.path.abspath(__file__))  # 脚本所在目录
P = os.path.join(ART, 'pages')
PY = sys.executable

print('=== 重渲染 ===')
r = subprocess.run([PY, '-u', 'render_pages_png.py'], cwd=ART, capture_output=True,
                   text=True, encoding='utf-8', errors='replace')
for line in (r.stdout or '').strip().splitlines():
    print('   ' + line)
if r.returncode != 0:
    print(r.stderr[-1500:])
    raise SystemExit('渲染失败')

# 清理旧包
for f in [x for x in os.listdir(ART) if x.endswith('.zip')]:
    os.remove(os.path.join(ART, f))
    print('清理旧包：%s' % f)

stamp = datetime.datetime.now().strftime('%H时%M分')
pngs = sorted(f for f in os.listdir(P) if f.endswith('.png') and not f.startswith('_'))
jpgs = sorted(f for f in os.listdir(P) if f.endswith('.jpg') and not f.startswith('_'))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


readme = """漫画解读 · 五页实跑报告 —— 长图说明
================================================
版本：v5（六层版 · 含向量化与三票制 · 五页样张）
生成时间：%s
图片：%d 张 1080 宽竖版长图

【一秒钟确认是最新版】
· 封面底部橙字：版本 v5（六层版 · 含向量化与三票制 · 五页样张）
· 第 3 页（流水线）标题：六层：A 负责切格子，B~F 负责读格子，含「完整方法要跑多少」表
· 第 9 页新章节「头图怎么变成向量」：三模型维度 768/512/384、L2 归一化、PCA 白化、编码后文件大小
· 第 10 页新章节「为什么要三个模型一起投票」：单模型留一判对率（SigLIP 92.2%% / CLIP 87.9%% /
  DINOv2 80.1%%，DINOv2 在玄离上崩到 47.8%%）+ 三种口径自检（84.9%% / 85.8%% / 90.8%%）+ AUC 0.932/0.970/0.976
· 第 15–19 页：五页样张各占一页（p0048 / p0236 / p0718 / p0875 / p0957）

【v5 新增（相对 v4）】
1. 新增「头图怎么变成向量」一节：编码四步（缩放 224 → 过模型 → L2 归一化 → 存盘）、
   三模型维度与文件大小、为什么白化、为什么不用分类器（加角色零成本/能给相似度/一次编码反复用），
   并诚实标注这三个都不是人脸识别模型
2. 新增「为什么要三个模型一起投票」一节 + 新配图：单模型按角色拆开的判对率、三种口径对比、
   集成救不了老君↔无限的原因
3. 五页样张全部放上（原来只有 p0048 一张），每页一张图 + 场景/认出人数/关键台词
4. 章节重排为 24 节，角标全部更新

【文件清单与 sha256】
%s
""" % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), len(pngs),
       '\n'.join('  %-24s %s' % (f, sha(os.path.join(P, f))[:40]) for f in pngs))

made = []
for tag, files in [('PNG', pngs), ('JPG', jpgs)]:
    zp = os.path.join(ART, '漫画解读_五页实跑_v5_%s_%s.zip' % (tag, stamp))
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr('00_版本说明.txt', readme)
        for f in files:
            z.write(os.path.join(P, f), f)
    made.append(zp)
    print('已打包：%s（%.2f MB）' % (os.path.basename(zp), os.path.getsize(zp) / 1048576))

# 校验
for zp in made:
    with zipfile.ZipFile(zp) as z:
        bad = [n for n in z.namelist() if n.endswith(('.png', '.jpg'))
               and os.path.exists(os.path.join(P, n))
               and sha(os.path.join(P, n)) != hashlib.sha256(z.read(n)).hexdigest()]
    with zipfile.ZipFile(zp) as z:
        n = len([x for x in z.namelist() if x.endswith(('.png', '.jpg'))])
    print('   %s：图 %d 张，与 pages 不一致 %d 个 %s'
          % (os.path.basename(zp), n, len(bad), '✅' if not bad else '❌'))

# 关键页单发
for src, dst in [('00_cover.png', '关键页_封面_v5.png'),
                 ('07b_embedding.png', '关键页_向量化.png'),
                 ('07c_ensemble.png', '关键页_三票制.png')]:
    if os.path.exists(os.path.join(P, src)):
        import shutil
        shutil.copy2(os.path.join(P, src), os.path.join(ART, dst))
        print('单页导出：%s（%s）' % (dst, src))
