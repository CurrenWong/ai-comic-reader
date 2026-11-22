# -*- coding: utf-8 -*-
"""区分两种来源徽章：无簇 vs 规则/扫描命中图。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\build_viewer.py'
s = io.open(P, encoding='utf-8').read()

s = s.replace("""            'source': 'nocluster',
        })""",
              """            'source': 'nocluster' if not real_pids else 'hits',
            'pids': real_pids,
        })""")

s = s.replace("""      ${p.source === 'nocluster' ? '<span class="pill" style="background:#fef3c7;color:#92400e">' +
          (p.pids && p.pids.length ? '规则/扫描命中图' : '无簇·规则筛人') + '</span>' : ''}""",
              """      ${p.source === 'nocluster'
          ? '<span class="pill" style="background:#fef3c7;color:#92400e">无簇·规则筛人</span>'
          : (p.source === 'hits'
             ? '<span class="pill" style="background:#e0e7ff;color:#3730a3">规则/扫描命中图</span>'
             : '')}""")

io.open(P, 'w', encoding='utf-8').write(s)
print('ok', "'source': 'nocluster' if not real_pids else 'hits'" in s, '规则/扫描命中图' in s)
