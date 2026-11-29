# -*- coding: utf-8 -*-
"""仓库整理（2026-11-25）：过期图片/产物 → _trash/；被取代的分析脚本 → tools/scratch/。
原则：① 只移动不删除，_trash 可恢复；② 文档引用着的东西不动；
      ③ 动的每一个都记进清单（data/tmp/cleanup_manifest.json）。
用法：python tools/util/cleanup_repo.py --dry   # 只看要动什么
      python tools/util/cleanup_repo.py         # 真动
"""
import glob
import io
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
DRY = '--dry' in sys.argv
STAMP = '2026-11-25'
TRASH = os.path.join('_trash', STAMP)
moves = []      # (src, dst, reason)


def plan(src, bucket, reason):
    if os.path.exists(src):
        moves.append((src, os.path.join(TRASH, bucket, os.path.basename(src.rstrip('\\/'))), reason))


# ---------- A. chars/ 里被取代的产物与过期拼图 ----------
for d in ['chars/头图聚类', 'chars/未知池排序', 'chars/未知角色候选', 'chars/名字线索',
          'chars/角色卡', 'chars/流程抽查', 'chars/直给区抽查', 'chars/红框复核',
          'chars/流程图', 'chars/img', 'chars/png']:
    plan(d, 'chars_expired', '被取代的分析产物/过期拼图（真值表路线之前的轮次）')
for f in ['chars/头图SigLIP聚类.md', 'chars/头图SigLIP聚类.png',
          'chars/头图分族统计.md', 'chars/头图分族统计.png']:
    plan(f, 'chars_expired', '被取代的聚类/分族图（结论已进 docs/FINDINGS.md）')
for f in glob.glob('chars/新角色/老者_候选_*.jpg') + glob.glob('chars/新角色/老者试跑_候选_*.jpg'):
    plan(f, 'chars_expired', '老者试跑的一次性候选图（现已改用 add_character.py 直接出图）')
for f in ['chars/新角色/明王_两路检索对照.jpg', 'chars/新角色/明王_检索对照.jpg']:
    plan(f, 'chars_expired', '明王检索过程的中间对照图（结论已进 FINDINGS；确认图与入表图保留）')

# ---------- B. data/ 里被取代的真值表 ----------
for f in ['data/truth_v2.json', 'data/truth_v3.json', 'data/truth_v4.json']:
    plan(f, 'data_superseded', '旧版真值表（唯一权威 = data/truth_final.json）')
for f in glob.glob('data/truth_final.json.bak_*'):
    plan(f, 'data_superseded', '加明王前的一次性备份（已提交进 git 历史）')

# ---------- C. data/tmp 里失去主人的中间产物 ----------
ORPHAN = ['v2_sheets.json', 'v2_summary.json', 'v4_sheets.json', 'v4_real_mixed.json',
          'split_sweep2.json', 'split_sweep3.json', 'modes.json', 'final_split.json',
          'largest_new_char.json', 'laozhe_seeds.txt', 'workload.json', 'workload_clf.json',
          'error_estimate.json', 'attr_groups.json', 'clf_calibration.json',
          'direct_spotcheck.json', 'dual_signal.json', 'encoder_cmp.json',
          'labeled_with_evidence.json', 'pool_pages.json', 'red_review.json',
          'seed_expand_sim.json', 'space_calib.json', 'support_analysis.json',
          'tag_separation.json', 'char_priority_final.json', 'priority.json',
          'new_char_candidates.json', '待人眼队列.csv', 'siglip_verify.png',
          'feat_eva02_r224.npy', 'feat_eva02_r336.npy', 'feat_eva02_tagger.npy',
          'feat_swinv2_tagger.npy', 'feat_eva02_tagger.json', 'logits_eva02_tagger.npy',
          'emb_sigliplarge384.npy', 'emb_sigliplarge384.json', 'emb_tta_siglip.npy',
          'emb_tta_siglip.json', 'emb_siglipB_variants.npz', 'truth_final_render.jpg']
for f in ORPHAN:
    plan(os.path.join('data/tmp', f), 'data_tmp',
         '其使用脚本已归档进 tools/scratch；保留的是当前流程要用的嵌入/标签/索引')
plan('data/tmp/ref_crops', 'data_tmp', '明王检索时的临时裁剪（已并入 cards 交付图）')

# ---------- D. 顶层垃圾 ----------
for f in ['0.04', '_5.log', '_rs.log', '_rs2.log', '_mn.log', '_mn2.log', '_mc.log',
          '_mp.log', '_pm.log']:
    plan(f, 'root_junk', '临时日志/误产生的文件')

# ---------- E. probe 的样图（脚本本身进 scratch） ----------
for f in glob.glob('probe/*.jpg'):
    plan(f, 'probe_samples', '第一轮 OCR/版面勘察的样图（勘察结论已在 docs/）')

# ---------- F. tools/util 里被取代的分析脚本 → tools/scratch ----------
MOVE_TO_SCRATCH = """
attr_strata.py build_prototype_cards.py build_v2_clusters.py build_v2_final.py
build_v3_clusters.py build_v4_and_sheets.py calibrate_clf.py char_hypotheses.py
cluster_guess.py cluster_heads.py cluster_name_hint.py cluster_pair_matrix.py
cluster_text_hints.py cluster_stats.py cmp_cluster_quality.py compare_clustering.py
compare_reduce_cluster.py detect_new_characters.py diag_mode3.py dual_signal_spotcheck.py
eval_anime_encoder.py evidence_labels.py explain_support.py explain_support_report.py
fair_reference.py final_calibration.py final_evidence_pack.py final_positioning_report.py
find_modes.py five_class_test.py flow_spotcheck.py improve_cluster.py
largest_new_char.py list_real_mixed.py make_correction.py make_final_plan.py
make_minority_review.py make_report_encoders.py make_v2_sheets.py make_v4_overview.py
make_visual_review.py migrate_truth_to_v2.py pool_seriation.py priority_final.py
priority_rank.py priority_rank2.py recalibrate_clf_primary.py red_review_cards.py
render_cluster_sheet.py resweep_split.py resweep_split3.py rule_labeler.py
seed_expand_grid.py seed_expand_sim.py seed_expand_v2.py space_calibration.py
spotcheck_direct.py supervised_attr.py tag_attributes.py test_anime_encoder.py
test_color_and_fast.py test_eva02_res.py test_prototypes.py validate_v2.py
verify_models.py repo_survey.py repo_survey2.py repo_survey3.py show_snippets.py
quick_preview.py
""".split()
for f in MOVE_TO_SCRATCH:
    s = os.path.join('tools/util', f)
    if os.path.exists(s):
        moves.append((s, os.path.join('tools/scratch', f),
                      '一次性分析脚本（结论已进 docs/FINDINGS.md）'))
for f in glob.glob('probe/*.py'):
    moves.append((f, os.path.join('tools/scratch/probe', os.path.basename(f)),
                  '第一轮可行性勘察脚本，已结束'))

# ---------- 执行 ----------
print('共计划移动 %d 项（DRY=%s）' % (len(moves), DRY))
bysrc = {}
for s, d, r in moves:
    bysrc.setdefault(d.split(os.sep)[1] if d.startswith('_trash') else 'tools/scratch',
                     []).append((s, r))
for k, v in bysrc.items():
    print('  → %-16s %d 项' % (k, len(v)))

if not DRY:
    for s, d, r in moves:
        os.makedirs(os.path.dirname(d), exist_ok=True)
        if os.path.exists(d):
            print('  ⚠ 目标已存在，跳过：%s' % d)
            continue
        shutil.move(s, d)
        print('  moved %-52s → %s' % (s, d))
    json.dump([{'src': s, 'dst': d, 'why': r} for s, d, r in moves],
              io.open('data/tmp/cleanup_manifest.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('\n清单已存 data/tmp/cleanup_manifest.json')
else:
    for s, d, r in moves[:15]:
        print('    %-52s → %s' % (s, d))
    print('    …（共 %d 项）' % len(moves))
