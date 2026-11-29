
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

## 整理脚本（2026-11-25）

- `cleanup_repo.py` —— 第一批移动器（chars/data/tmp 过期产物 + 68 个脚本归档），`--dry` 可预演
- `trash_big_three.py` —— 第二批：`.venv-cv`/`models`/`plan` 入 `_trash`，先做在用脚本依赖检查
- `sync_counts.py` / `dehardcode_counts2.py` —— 把文档里硬编码的脚本数量/真值表条数改成动态指向
- `show_coverage.py` —— 打印文档覆盖与硬写检查的结论

留在 `tools/util/` 的两条可复用流水线（以后加新角色用）：
- `panel_match.py <参考图>` —— 参考图与全库 4274 画格做原图匹配**自检**
  （>0.95 = 漫画原格；~0.88 = 域外 promo 图，检索不可自证）
- `ref_search.py <参考图> [角色名]` —— VLM 定位卡面头部 → 同预处理编码 → 全库排序

## 全仓整理：被取代的分析脚本（2026-11-25 归档，共 68 个 + probe 4 个）

`tools/util/` 当时有 86 个脚本，大多是过去几轮的一次性分析，**结论均已写进
`docs/FINDINGS.md`**，代码移到这里留档。清单与理由见 `docs/CLEANUP.md`：

- 聚类/分族/校准：`cluster_*.py`、`build_v2_clusters.py`、`build_v2_final.py`、
  `build_v3_clusters.py`、`build_v4_and_sheets.py`、`make_v2_sheets.py`、`make_v4_overview.py`、
  `improve_cluster.py`、`compare_clustering.py`、`compare_reduce_cluster.py`、
  `cmp_cluster_quality.py`、`resweep_split*.py`、`cluster_text_hints.py`、`render_cluster_sheet.py`
- 原型/证据/复核台：`build_prototype_cards.py`、`test_prototypes.py`、`evidence_labels.py`、
  `final_evidence_pack.py`、`explain_support*.py`、`spotcheck_direct.py`、
  `dual_signal_spotcheck.py`、`flow_spotcheck.py`、`red_review_cards.py`、
  `make_minority_review.py`、`make_visual_review.py`、`make_correction.py`、`diag_mode3.py`
- 编码器/分类器评测：`test_anime_encoder.py`、`eval_anime_encoder.py`、`test_color_and_fast.py`、
  `test_eva02_res.py`、`verify_models.py`、`calibrate_clf.py`、`recalibrate_clf_primary.py`、
  `rule_labeler.py`、`supervised_attr.py`、`attr_strata.py`、`tag_attributes.py`、
  `space_calibration.py`、`fair_reference.py`、`final_calibration.py`、`five_class_test.py`
- 候选池/优先级：`priority_*.py`、`seed_expand_*.py`、`pool_seriation.py`、`detect_new_characters.py`、
  `largest_new_char.py`、`list_real_mixed.py`、`char_hypotheses.py`、`find_modes.py`、
  `make_final_plan.py`、`final_positioning_report.py`、`make_report_encoders.py`、
  `migrate_truth_to_v2.py`、`validate_v2.py`、`cluster_name_hint.py`、`cluster_guess.py`、
  `cluster_pair_matrix.py`、`cluster_stats.py`
- 其它：`repo_survey*.py`、`show_snippets.py`、`quick_preview.py`
- `probe/`（4 个）：第一轮 EPUB/OCR/版面可行性勘察脚本
- 五页解读（2026-11-28）：`fix_pages5_text_v1.py`（台词精校第一版：逐行抄录，行号映射错位——VLM 会把
  OCR 碎片并成整句，已被 `fix_pages5_bubbles.py` 取代）、`align_textfix_abandoned.py`（字符级/气泡级
  对齐方案：短中文片段字符重叠太多，整页塌成一组，已弃用；最终改用「让 VLM 直接输出气泡→行号映射」）

> 留在 `tools/util/` 的是**当前流程在用**的，每个在 `docs/REPO.md` 第二节有一句话说明。

## 五页解读成文（2026-11-29）的一次性探查/抽取脚本

为写「漫画解读流水线 + 五页实跑」那篇长文（文章成品在工作区 `articles/comic-pages5/`，不在本仓库），
跑完即归档，结论已写进文章与 `docs/五页解读流程测试_完整重跑.md`：

- survey_article_src.py —— 列出候选文档大小与 `data/tmp` 里与五页相关的产物，找文章素材
- survey_interp.py —— 列 `tools/interp/`（解读侧脚本）与 `data/tmp/interp5c/`（五页产物）结构
- survey_pages5_out.py —— 定位五页结果目录与 `data/tmp` 根下的文件
- read_pages5.py —— 读 `data/tmp/pages5.json`（实测是混淆度矩阵，不是逐页结果）
- extract_article_data.py —— 从《五页解读_完整版.md》抽逐页精确数字（格/气泡/行/人物/确认/疑似/未认出）
- extract_quotes.py —— 从同一份 md 的「逐格台本」抽每页台词（带说话人与身份）
- audit_models_used.py —— 盘点**完整方法**用到的全部模型 + 全书规模（1028 页 / 102 章）
  （用于纠正"本地复用=不要模型"的误导表述：A 层分格每页 1 次视觉调用、C 层每页 1 次、E 层每 5 页 1 次文本调用）
- check_A_layer.py —— 查 A 层（分格层）在项目里的定义，以及五页产物是否已进仓库
- dig_model_scores.py —— 汇总三模型各自表现与集成口径自检数字（文章「为什么三个模型一起投票」那节的出处）
- dig_embedding_code.py —— 从 `step06b_head_identity.py` 提取编码/集成实现细节（模型 ID、维度、白化、门限）
- dig_render_sheets.py —— 从 `tools/interp/render_sheets.py` 提取「解读框版」的版式公式
  （画面区高 = 原页高 × min(2.0, 1100/页宽)，台本文字从 `H2+34` 开始）—— 裁样张就靠它

> 提醒：`data/tmp/` **不在 git 里**（.gitignore），所以上面脚本依赖的 `data/tmp/interp5c/` 对外不可见；
> 对外引用请用仓库内的 `docs/五页解读流程测试_完整重跑.md` 与 `docs/P0试点报告_5页.md`。
