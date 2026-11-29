# 这个目录是空的

文章里「五页样张」用到的 5 张图（`sample_p0048.jpg` 等）**含原书画面，未随仓库开源**。

要完整渲染长图，请把你自己那份解读框版裁图放进本目录，命名如下：

```
sample_p0048.jpg
sample_p0236.jpg
sample_p0718.jpg
sample_p0875.jpg
sample_p0957.jpg
```

裁剪方式见 `../crop_five_samples_exact.py`（按 `tools/interp/render_sheets.py` 的版式公式
算出画面区高度 = 原页高 × min(2.0, 1100/页宽)，只裁画面部分，去掉底部的逐格台本文字）。

不放入这五张图也能渲染，但 `render_pages_png.py` 会因图片 404 而中止 —— 这是刻意的：
宁可报错，也不要出一份缺图的成品。
