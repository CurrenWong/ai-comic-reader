# -*- coding: utf-8 -*-
"""盘点第二轮：顶层可疑文件/目录来路 + 过期产物是否被文档引用。"""
import io
import os
import subprocess

os.chdir(r'D:\Project\AI_comic_reader')


def mb(p):
    if os.path.isfile(p):
        return '%.2f MB' % (os.path.getsize(p) / 1048576)
    t = 0
    for r, _, fs in os.walk(p):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(r, f))
            except Exception:
                pass
    return '%.1f MB' % (t / 1048576)


print('=== 顶层可疑项 ===')
for p in ['0.04', '_5.log', '.gitignore', 'README.md']:
    if os.path.exists(p):
        print('  %-12s %-10s' % (p, mb(p)))
        if os.path.isfile(p) and os.path.getsize(p) < 3000:
            try:
                print('     内容前 200 字：%s' % io.open(
                    p, encoding='utf-8', errors='replace').read()[:200].replace('\n', ' | '))
            except Exception as e:
                print('     读取失败 %s' % e)

print('\n=== 顶层目录是什么（看样本文件名）===')
for d in ['.venv-cv', 'src', 'models', 'plan', 'probe', 'chapters', 'docs', 'tools']:
    if not os.path.isdir(d):
        continue
    ent = []
    for r, ds, fs in os.walk(d):
        for f in fs[:3]:
            ent.append(os.path.relpath(os.path.join(r, f), d))
        if len(ent) > 7:
            break
    print('  %-10s %-10s %s' % (d, mb(d), ent[:6]))

print('\n=== 各目录是否被 git 跟踪 ===')
r = subprocess.run(['git', 'ls-files'], capture_output=True, text=True)
tf = [x for x in r.stdout.splitlines() if x.strip()]
for d in ['.venv-cv', 'src', 'models', 'plan', 'probe', 'chapters', 'docs', 'tools',
          'chars', 'data']:
    n = len([x for x in tf if x.startswith(d + '/')])
    print('  %-10s 跟踪 %4d 个' % (d, n))

print('\n=== .gitignore 内容 ===')
print(io.open('.gitignore', encoding='utf-8').read())

print('=== 文档里是否引用这些过期产物目录 ===')
names = ['头图聚类', '未知池排序', '未知角色候选', '名字线索', '角色卡', '流程抽查',
         '直给区抽查', '红框复核', '流程图', '头图SigLIP聚类', '头图分族统计',
         '真值表验证', 'chars/png', 'chars/img', 'truth_v2', 'truth_v3', 'truth_v4',
         'rule_清凝', 'named_清凝', 'clusters.json', 'casts2', 'person_graph3',
         'head_bbox', 'tag_prob_r224', 'prototypes.json', 'pred_fused', 'emb_extra']
docs = {}
for p in ['AGENTS.md', 'README.md', 'docs/REPO.md', 'docs/FINDINGS.md',
          'chars/README.md', 'tools/scratch/README.md']:
    if os.path.exists(p):
        docs[p] = io.open(p, encoding='utf-8').read()
for n in names:
    hit = [os.path.basename(p) for p, s in docs.items() if n in s]
    print('  %-18s %s' % (n, hit or '（无文档引用）'))
