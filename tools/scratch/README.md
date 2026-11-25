
## 依赖已作废真值表的脚本（2026-11-23 归档）

唯一真值表改为 `data/truth_final.json`（34 条）后，以下脚本不再维护，勿再运行：

- add_ref_sim.py
- apply_auto_labels.py
- apply_crosscheck.py
- apply_labels_v3.py
- apply_names_k.py
- apply_review.py
- assign_check_img.py
- auto_label.py
- auto_label_v2.py
- auto_label_v3.py
- build_review_html.py
- check_pages.py
- cluster_attrs.py
- cluster_attrs_v2.py
- color_separability.py
- crosscheck.py
- embed_eval.py
- eval_clean.py
- eval_clip.py
- fix_daicircle.py
- laojun_baidai_sheet.py
- make_truth_v3.py
- rebuild_clusters.py
- recover_names.py
- wuxian_add.py
- wuxian_add2.py
- wuxian_check_img.py
- wuxian_color.py
- wuxian_round2.py
- wuxian_split.py
- wuxian_write.py

## 明王入表这轮的一次性脚本（2026-11-25 归档）

真值表加了第 5 个角色「明王」（163 → 193 条）后归档，均已跑完、无需再运行：

- add_mingwang_truth.py —— 把用户确认的 30 张写进 `data/truth_final.json`（含冲突/重复检查）
- mingwang_corrected.py —— 按真实名字位置重出明王台词页/头图拼图（更正串号页号那轮）
- mingwang_finalize.py —— 补 entries/n/pages 字段 + 重渲染 + 5 类留一验证
- mingwang_native.py / mingwang_native2.py —— 用「台词画格内头图」当原生参考的失败路线
  （那 8 张被四分类器判成老君5/清凝3 → 名字出现的格子里的人不是他本人）
- mingwang_panel_ref.py —— 用原图匹配命中的画格反推头图
- mingwang_wrapup.py —— 更新人物卡/AGENTS.md + 出「入表 30 张」图
- ref_compare_and_card.py —— 出卡片检索 top30 与四人对照图 + 建 `data/characters.json`
- ref_search2.py —— 9 种裁剪自动搜优 + 三项可靠性验证（抱团/四分类/台词页富集）
- check_name_sources.py / check_who.py —— 核对各名字位置文件口径（抓出我引用串号的错误）
- identify_upload.py —— 用 SigLIP 匹配判断用户上传的图是哪张产出（0.9992 命中）
- quick_preview.py —— 真值表 PNG 压成可发送的预览图
- show_snippets.py —— 查看文件指定行段的小工具

留在 `tools/util/` 的两条可复用流水线（以后加新角色用）：
- `panel_match.py <参考图>` —— 参考图与全库 4274 画格做原图匹配**自检**
  （>0.95 = 漫画原格；~0.88 = 域外 promo 图，检索不可自证）
- `ref_search.py <参考图> [角色名]` —— VLM 定位卡面头部 → 同预处理编码 → 全库排序
