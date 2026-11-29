# -*- coding: utf-8 -*-
"""建文章配图：逐层漏斗 / 每页身份分布 / D层口径演进 / 锚点覆盖率 / 成本外推。

数据源：data/tmp/interp5c/stat.json + 五页解读_完整版.md（抽取结果 article_data.json）
"""
import json
import os
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

REPO = os.environ.get('AI_COMIC_READER',
                       os.path.abspath(os.path.join(os.path.dirname(__file__),
                                                    '..', '..')))
ART = os.path.dirname(os.path.abspath(__file__))  # 脚本所在目录
FIG = os.path.join(ART, 'figs')
os.makedirs(FIG, exist_ok=True)
os.makedirs(os.path.join(ART, 'img'), exist_ok=True)

# ---------- 中文字体 ----------
cands = ['Microsoft YaHei', 'Microsoft YaHei UI', 'SimHei', 'Noto Sans CJK SC',
         'Source Han Sans SC', 'DengXian']
have = {f.name for f in font_manager.fontManager.ttflist}
pick = next((c for c in cands if c in have), None)
print('可用中文字体：%s' % (pick or '（无，用 DejaVu 会出豆腐块）'))
plt.rcParams['font.sans-serif'] = [pick, 'DejaVu Sans'] if pick else ['DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

BG = '#FBF8F3'
BLUE = '#1F3BE0'
ORANGE = '#FF6B4A'
INK = '#22252B'
GREY = '#8A8F98'
GREEN = '#2E9E6B'


def style(ax):
    ax.set_facecolor(BG)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'):
        ax.spines[s].set_color('#D9D2C4')
    ax.tick_params(colors=INK, labelsize=13, length=0)
    ax.grid(axis='x', color='#E7E1D5', lw=1, zorder=0)
    ax.set_axisbelow(True)


data = json.load(open(os.path.join(ART, 'article_data.json'), encoding='utf-8'))
stat = data['stat']
pages = data['pages']

# ============ 图1：五页逐层漏斗（人物视角） ============
fig, ax = plt.subplots(figsize=(11, 5.8), dpi=190, facecolor=BG)
stages = ['页内出现的人物\n（C 层定位 100%）', '和本页档案照对上位置\n（D 层 60%）',
          '从档案照继承到名字\n（口径 A）']
vals = [57, 34, 18]
cols = [GREY, BLUE, GREEN]
bars = ax.barh(range(len(vals))[::-1], vals, color=cols, height=0.5, zorder=3)
for i, (b, v) in enumerate(zip(bars, vals)):
    ax.text(v + 0.8, b.get_y() + b.get_height() / 2, '%d 人' % v,
            va='center', fontsize=16, color=INK, fontweight='bold')
    if i:
        ax.text(v + 9.5, b.get_y() + b.get_height() / 2, '%.0f%%' % (v / vals[0] * 100),
                va='center', fontsize=14, color=GREY)
ax.set_yticks(range(len(vals))[::-1])
ax.set_yticklabels(stages, fontsize=13.5, color=INK)
ax.set_xlim(0, 66)
ax.set_xticks([])
style(ax)
ax.grid(False)
ax.set_title('五页实测：57 个人物里，18 个拿到了名字', fontsize=19, color=INK,
             fontweight='bold', pad=16, loc='left')
ax.text(0.0, -0.085, '其余 38 人（67%）判为「未认出」——不是模型判错，是那些档案照还没贴名字',
        fontsize=13, color=ORANGE, transform=ax.transAxes)
ax.text(0.0, -0.135, '数据：p48 / p236 / p718 / p875 / p957 ｜ 口径 A（名字只信档案照这一条路）',
        fontsize=12, color=GREY, transform=ax.transAxes)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig1_funnel.png'), facecolor=BG, bbox_inches='tight')
plt.close(fig)

# ============ 图2：每页身份分布（堆叠柱） ============
fig, ax = plt.subplots(figsize=(11, 6), dpi=190, facecolor=BG)
ids = [p['id'].replace('p0', 'p').replace('p00', 'p') for p in pages]
conf = [p.get('confirmed_n', 0) for p in pages]
susp = [p.get('suspect_n', 0) for p in pages]
unre = [p.get('unrec_n', 0) for p in pages]
x = range(len(pages))
b1 = ax.bar(x, conf, color=GREEN, width=0.56, label='确认身份', zorder=3)
b2 = ax.bar(x, susp, bottom=conf, color=ORANGE, width=0.56, label='疑似（擦线，待人工）', zorder=3)
bot = [c + s for c, s in zip(conf, susp)]
b3 = ax.bar(x, unre, bottom=bot, color='#D9D2C4', width=0.56, label='未认出', zorder=3)
for i, p in enumerate(pages):
    tot = conf[i] + susp[i] + unre[i]
    ax.text(i, tot + 0.7, '%d/%d 人物' % (conf[i], tot), ha='center', fontsize=13.5,
            color=INK, fontweight='bold')
ax.set_xticks(list(x))
ax.set_xticklabels(['%s\n%s\n%d格·%d气泡' % (p['id'].replace('p00', 'p').replace('p0', 'p'),
                                          p['title'], p['n_panels'], p['n_bubbles'])
                    for p in pages], fontsize=13, color=INK)
ax.set_ylim(0, 19)
ax.set_yticks([])
ax.legend(loc='upper right', frameon=False, fontsize=13, labelcolor=INK)
style(ax)
ax.grid(False)
ax.set_title('五页身份分布：结构全认出，名字只认出三分之一', fontsize=19, color=INK,
             fontweight='bold', pad=16, loc='left')
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig2_perpage.png'), facecolor=BG, bbox_inches='tight')
plt.close(fig)

# ============ 图3：D 层三种口径 ============
fig, ax = plt.subplots(figsize=(11, 5.6), dpi=190, facecolor=BG)
labels = ['最早：裁人物框\n去和档案照比', '本轮：仍裁人物框\n（口径不对）',
          '本轮正解：\n和档案照对上位置']
vals = [11, 32, 60]
notes = ['9 / 79 人', '18 / 57 人（裁图口径）', '34 / 57 人对上了']
cols = [GREY, ORANGE, BLUE]
bars = ax.bar(range(3), vals, color=cols, width=0.46, zorder=3)
for i, (b, v, n) in enumerate(zip(bars, vals, notes)):
    ax.text(b.get_x() + b.get_width() / 2, v + 1.4, '%d%%' % v, ha='center',
            fontsize=19, color=INK, fontweight='bold')
    ax.text(b.get_x() + b.get_width() / 2, v + 7.2, n, ha='center', fontsize=12.5, color=GREY)
ax.set_xticks(range(3))
ax.set_xticklabels(labels, fontsize=13.5, color=INK)
ax.set_ylim(0, 78)
ax.set_yticks([])
style(ax)
ax.grid(False)
ax.set_title('同一个问题，三种做法：名字该从「档案照」继承，不是拿人物框去猜',
             fontsize=18, color=INK, fontweight='bold', pad=16, loc='left')
ax.text(0.0, -0.14, '注：最后一根的 60% 是「和档案照对上了」，其中 32%（18/57）真正拿到名字',
        fontsize=12.5, color=GREY, transform=ax.transAxes)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig3_dlayer.png'), facecolor=BG, bbox_inches='tight')
plt.close(fig)

# ============ 图4：锚点覆盖率 = 天花板 ============
fig, ax = plt.subplots(figsize=(11, 5.4), dpi=190, facecolor=BG)
cats = ['全书档案照\n3387 张', '这五页用到的\n50 张']
pcts = [38.5, 46.0]
have_id = [1305, 23]
bars = ax.bar(range(2), pcts, color=[BLUE, GREEN], width=0.34, zorder=3)
for i, (b, v, h) in enumerate(zip(bars, pcts, have_id)):
    ax.text(b.get_x() + b.get_width() / 2, v + 1.4, '%.1f%%' % v, ha='center',
            fontsize=18, color=INK, fontweight='bold')
    ax.text(b.get_x() + b.get_width() / 2, v / 2, '已贴名字\n%d 张' % h, ha='center', fontsize=13,
            color='white', fontweight='bold')
    ax.text(b.get_x() + b.get_width() / 2, -8.5, '还没贴名字：%d 张' % (3387 - h) if i == 0
            else '还没贴名字：%d 张' % (50 - h), ha='center', fontsize=12, color=GREY)
ax.set_xticks(range(2))
ax.set_xticklabels(cats, fontsize=14, color=INK)
ax.set_ylim(0, 58)
ax.set_yticks([])
style(ax)
ax.grid(False)
ax.set_title('为什么「未认出」这么多：贴标覆盖率就是天花板', fontsize=19, color=INK,
             fontweight='bold', pad=16, loc='left')
ax.text(0.0, 0.92, '还没贴名字的档案照，模型再准也认不出', fontsize=13, color=ORANGE,
        transform=ax.transAxes)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig4_coverage.png'), facecolor=BG, bbox_inches='tight')
plt.close(fig)

# ============ 图5：本次增量 vs 从零跑全书 ============
fig, ax = plt.subplots(figsize=(11, 5.8), dpi=190, facecolor=BG)
ax.set_xlim(0, 100)
ax.set_ylim(-9, 113)
ax.axis('off')


def card(x, y, w, h, color, title, lines):
    ax.add_patch(plt.Rectangle((x, y), w, h, facecolor='#ffffff',
                               edgecolor=color, lw=2.5, zorder=3))
    ax.add_patch(plt.Rectangle((x, y + h - 5.5), w, 5.5, facecolor=color,
                               edgecolor='none', zorder=4))
    ax.text(x + 2.5, y + h - 2.8, title, fontsize=17, color='white',
            fontweight='bold', va='center', zorder=5)
    yy = y + h - 11
    for txt, big in lines:
        ax.text(x + 3, yy, txt, fontsize=15, color=INK, va='center', zorder=5)
        if big:
            ax.text(x + w - 3, yy, big, fontsize=24, color=color, va='center',
                    ha='right', fontweight='bold', zorder=5)
        yy -= 9


card(3, 52, 94, 44, GREEN, '本次 5 页实跑（增量）', [
    ('C 层联合判定（每页 1 次）', '5 次'),
    ('E 层叙事（5 页合 1 次）', '1 次'),
    ('耗时', '381 秒'),
])
card(3, 4, 94, 44, BLUE, '从零跑完整本（1028 页 / 102 章）', [
    ('A 层分格 + C 层解读（各 1 次/页）', '2056 次'),
    ('E 层叙事 + 章节摘要 + 多候选复核', '约 250 次'),
    ('合计模型调用量', '≈ 2300 次'),
])
ax.text(50, 111, '模型调用量：本次 6 次 vs 从零跑 ≈2300 次',
        fontsize=19, color=INK, fontweight='bold', va='top', ha='center')
ax.text(50, -7, '本地跑的部分：OCR 约 94 分钟 CPU · 3387 张脸首次编码 · 头像检测与嵌入比对不产生 API 费用',
        fontsize=12.5, color=GREY, va='bottom', ha='center')
fig.savefig(os.path.join(FIG, 'fig5_cost.png'), facecolor=BG, bbox_inches='tight')
plt.close(fig)

# ============ 真实产物样张 ============
src = os.path.join(REPO, r'data/tmp/interp5c/p0048_解读框版v2.jpg')
dst = os.path.join(ART, 'img', 'p0048_解读框版v2.jpg')
shutil.copy2(src, dst)
from PIL import Image
im = Image.open(dst)
print('样张尺寸 %s，%.0f KB' % (im.size, os.path.getsize(dst) / 1024))
if im.size[0] > 1080:
    im = im.resize((1080, int(im.size[1] * 1080 / im.size[0])), Image.LANCZOS)
    im.save(dst, quality=92)
    print('  已压到 1080 宽：%s' % (im.size,))

print('\n图已生成：')
for f in sorted(os.listdir(FIG)):
    print('   %-24s %.0f KB' % (f, os.path.getsize(os.path.join(FIG, f)) / 1024))
