# -*- coding: utf-8 -*-
"""把结构化属性并进核对台（每簇显示发色/瞳色/头饰/耳形/配饰/特征）。"""
import io

P = r'D:\Project\AI_comic_reader\tools\util\build_review_html.py'
s = io.open(P, encoding='utf-8').read()

if "'attrs'" not in s:
    s = s.replace("""clusters = json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))""",
                  """clusters = json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))
ATTRS = json.load(open('data/tmp/cluster_attrs.json', encoding='utf-8'))""")

    s = s.replace("""    items.append({'id': c['id'], 'n': len(files), 'pages': c['pages'],
                  'cons': c.get('cons', 0), 'desc': c['descs'][0] if c['descs'] else '',
                  'files': files[:24], 'descs': c['descs'][:24]})""",
                  """    items.append({'id': c['id'], 'n': len(files), 'pages': c['pages'],
                  'cons': c.get('cons', 0), 'desc': c['descs'][0] if c['descs'] else '',
                  'files': files[:24], 'descs': c['descs'][:24],
                  'attrs': ATTRS.get(c['id'], {}).get('attrs', {})})""")

    s = s.replace("""    '<div class="meta">'+esc(c.desc)+'</div>'+""",
                  """    '<div class="meta">'+esc(c.desc)+'</div>'+
    '<div class="meta">'+attrLine(c.attrs)+'</div>'+""")

    s = s.replace("""function thumbHtml(cid, f){""",
                  """function attrLine(attrs){
  if(!attrs) return '';
  const vals = Object.values(attrs);
  const pick = f => { const c={}; vals.forEach(v=>{ const x=(v[f]||'').trim(); if(x) c[x]=(c[x]||0)+1; });
    const e=Object.entries(c).sort((a,b)=>b[1]-a[1]); return e.length?e[0][0]:''; };
  const parts=[['发',pick('hair')],['瞳',pick('eyes')],['饰',pick('wear')],
               ['耳',pick('ears')],['配',pick('acc')],['特',pick('mark')]];
  return parts.filter(p=>p[1] && p[1]!=='不清').map(p=>p[0]+':'+p[1]).join('　');
}
function thumbHtml(cid, f){""")

    io.open(P, 'w', encoding='utf-8').write(s)
    print('已并入属性')
else:
    print('已存在')

import ast
ast.parse(io.open(P, encoding='utf-8').read())
print('ok')
