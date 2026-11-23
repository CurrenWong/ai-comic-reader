# -*- coding: utf-8 -*-
"""从 data/tmp/verify_full.json 打一张干净的汇总表。"""
import io
import json

r = json.load(io.open(r'D:\Project\AI_comic_reader\data\tmp\verify_full.json',
                      encoding='utf-8'))
P = ['清凝', '老君', '无限', '玄离']
print('锚点：%d' % list(r.values())[0]['n'])
print('%-18s %7s %9s %9s %9s %9s %9s | 域内 %6s 域外 %6s' %
      ('模型', '总1-NN', '类中心', *P, 'heads_v4', '参考图'))
for k, v in r.items():
    per = [('%d/%d' % (v['per'][p]['ok'], v['per'][p]['n'])) for p in P]
    print('%-18s %6.1f%% %8.1f%% %9s %9s %9s %9s | %5.1f%% %5.1f%%'
          % (k, v['overall_1nn'] * 100, v['overall_centroid'] * 100, *per,
             v['acc_heads_v4'] * 100, v['acc_refs'] * 100))
print('\n混淆矩阵（行=真值，列=判成）：')
for k, v in r.items():
    print(' %s' % k)
    print('        ' + ''.join('%8s' % p for p in P))
    for p in P:
        print('  %-5s ' % p + ''.join('%8d' % v['cm'][p][q] for q in P))
print('\n各模型「不像自己」检出（留一最高相似度低于阈值）：')
for k, v in r.items():
    wk = [kk for kk in v if kk.startswith('unlike_self')]
    w = v[wk[0]] if wk else []
    print('  %-18s %d 条  %s' % (k, len(w), [x['file'].split('/')[-1] for x in w]))
