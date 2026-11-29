# 长图文章：《让漫画自己说话：漫画解读的六层流水线与五页实跑》

这是把本仓库的解读流水线（A~F）与五页实跑结果写成的一篇文章的**源文件**。
文章已分发到公众号与六个文字平台（只进草稿箱），这里是它的可复现源。

## 文件

| 文件 | 说明 |
| --- | --- |
| `article.html` | **长图版源**：24 个 `<section class="page">`，每个 section 渲染成一张 1080 宽竖图（公众号用） |
| `article.md` | **文本版源**：精简后的 Markdown（约 6000 字），供知乎 / CSDN / 掘金 / 百家号 / B站 / 东方财富 |
| `cover.html` / `cover.png` / `cover.jpg` | 封面（900×383；jpg 约 33 KB，公众号封面要求 <64 KB） |
| `figs/fig1..fig6.png` | 六张按实跑数据重绘的配图 |
| `build_figs.py` / `make_fig6.py` | 用 matplotlib 生成上面这些图的脚本 |
| `render_pages_png.py` | 把 `article.html` 逐节渲染成 1080 宽 PNG/JPG |
| `render_cover.py` | 渲染封面 |
| `crop_five_samples_exact.py` | 按版式公式裁剪「解读框版」样张（只留画面部分） |
| `article_data.json` / `quotes.json` | 从 `data/tmp/interp5c/五页解读_完整版.md` 抽出的逐页数字与台词 |
| `img/` | **空的**，理由见 `img/README.md` |

## 怎么渲染长图

```bash
# 1) 准备 KaTeX 本地资产（仓库不带第三方 JS/fonts）
#    从 multi-platform-post / wechat-image-post skill 目录复制，或 npm i katex 后取 dist
cp -r <skill>/katex_assets ./katex_assets

# 2) 准备五张样张（含原作画面，见 img/README.md）
#    sample_p0048.jpg / p0236 / p0718 / p0875 / p0957

# 3) 渲染（本地起 http，逐节截图，另存 JPG）
python render_pages_png.py     # 产物在 pages/，24 张 PNG + 24 张 JPG
```

渲染脚本会先等 `window.__mathDone === true` 和所有图片加载完成，**图片 404 会直接报错中止**——
这是刻意的防线。

## 文章里的数字从哪来

所有数字来自同一次实跑，出处都在仓库里：

- `docs/五页解读流程测试_完整重跑.md` —— 五页逐层指标、逐人身份表、F 层校验结果
- `docs/P0试点报告_5页.md` —— 最早一轮试点与「域不匹配」根因的排查过程
- `docs/PIPELINE.md` —— 主线 20 步与依赖顺序
- `data/truth_final.json` —— 唯一权威真值表（角色 → 头像清单）
- `tools/interp/run_pages.py` —— B→C→D→E→F 的执行脚本

关键口径（避免误读）：

| 项 | 数值 |
| --- | --- |
| 本书规模 | 1028 页 / 102 章 |
| 五页实跑**增量** | 6 次模型调用（C 层 5 + E 层 1）/ 381 秒 |
| 完整方法从零跑全书 | 每页至少 2 次视觉调用，合计约 2300 次 |
| A 分格 / C 联合判定 | 视觉模型 qwen3-vl-plus，各每页 1 次 |
| B 台词 | 本地 OCR 引擎（CPU 约 5.5 s/页） |
| D 身份 | 本地嵌入 SigLIP-B/16-224(768) + CLIP ViT-B/32(512) + DINOv2-small(384) |
| E 叙事 | 文本模型 qwen-plus，每 5 页合 1 次 |
| F 校验 | 规则判断，不跑模型 |
| 五页结果 | 26 格 / 80 气泡 / 139 行 / 57 人物；18 确认身份（32%） |

⚠️ 注意：`data/tmp/` 不在 git 里，所以上面依赖它的抽取脚本需要本地有那次实跑的产物才能重跑。
