# -*- coding: utf-8 -*-
"""生成 chars/人物核对台.html：一次看完所有簇，填名字 + 标记错图 + 导出。

数据：
  data/tmp/clusters_v2.json     簇（含 members 图、描述、页）
  data/names_k_files.json       已命名人物的图集合
导出格式（交给 apply_review.py 回写）：
  {"names": {"K001": "清凝"}, "exclude": {"K001": ["chars/temp/heads_v4/xxxx.jpg"]}}
"""
import io
import json
import os

ROOT = r'D:\Project\AI_comic_reader'
os.chdir(ROOT)

clusters = json.load(open('data/tmp/clusters_v2.json', encoding='utf-8'))
ATTRS = json.load(open('data/tmp/cluster_attrs_v2.json', encoding='utf-8'))
named = json.load(open('data/names_k_files.json', encoding='utf-8'))

named_files = {f for fs in named.values() for f in fs}
items = []
for c in clusters:
    if c['n'] < 6:
        continue
    files = [f for f in c['files'] if f not in named_files]
    if not files:
        continue
    items.append({'id': c['id'], 'n': len(files), 'pages': c['pages'],
                  'cons': c.get('cons', 0), 'desc': c['descs'][0] if c['descs'] else '',
                  'files': files[:24], 'descs': c['descs'][:24],
                  'attrs': ATTRS.get(c['id'], {}).get('attrs', {})})

# 文件 → 页号（从 heads_full.jsonl 建映射）
f2p = {}
for line in io.open('data/tmp/heads_full.jsonl', encoding='utf-8'):
    r = json.loads(line)
    for h in r['heads']:
        f2p.setdefault(h['file'], int(r['page']))

people = []
for name, fs in named.items():
    pages = sorted({f2p[f] for f in fs if f in f2p})
    people.append({'name': name, 'n': len(fs), 'pages': pages,
                   'files': fs[:12]})

payload = {'clusters': items, 'people': people}

TPL = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>人物核对台</title>
<style>
*{box-sizing:border-box}
body{margin:0;font:14px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
     background:#f6f7f9;color:#1f2328}
header{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid #e3e4e8;
       padding:10px 16px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
h1{font-size:15px;margin:0}
input[type=search]{padding:6px 10px;border:1px solid #e3e4e8;border-radius:6px;width:210px}
button{padding:6px 12px;border:1px solid #e3e4e8;background:#fff;border-radius:6px;cursor:pointer}
button.p{background:#2563eb;color:#fff;border-color:#2563eb}
.card{background:#fff;border:1px solid #e3e4e8;border-radius:10px;padding:14px;margin:0 16px 14px}
.card h2{font-size:16px;margin:0 0 4px}
.meta{color:#6b7280;font-size:12px;margin-bottom:8px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:8px;margin-top:8px}
.thumb{position:relative;border:1px solid #e3e4e8;border-radius:6px;overflow:hidden;
       background:#fafafa;aspect-ratio:3/4}
.thumb img{width:100%;height:100%;object-fit:cover;display:block}
.thumb .x{position:absolute;top:2px;right:2px;background:rgba(220,38,38,.92);color:#fff;
          border:0;border-radius:4px;font-size:11px;padding:0 5px;cursor:pointer;opacity:0}
.thumb:hover .x{opacity:1}
.thumb.out{opacity:.3;filter:grayscale(1)}
.name{margin:8px 0 0;width:260px;padding:7px 10px;border:1px solid #e3e4e8;border-radius:6px}
.tag{display:inline-block;background:#eef2ff;color:#3730a3;border-radius:999px;
     padding:1px 9px;font-size:12px;margin-right:6px}
.tag.ok{background:#dcfce7;color:#166534}
section{padding-top:10px}
</style></head><body>
<header>
  <h1>人物核对台</h1>
  <input type="search" id="q" placeholder="搜簇号 / 名字 / 描述">
  <button id="exp" class="p">导出命名结果</button>
  <span class="meta" id="stat"></span>
</header>
<section id="people"><h3 style="margin:10px 16px">已命名</h3></section>
<section id="list"></section>
<dialog id="dlg" style="border:0;border-radius:10px;padding:0;width:min(720px,92vw)">
  <div style="padding:12px 16px;border-bottom:1px solid #e3e4e8;font-weight:600">导出结果</div>
  <div style="padding:12px 16px"><textarea id="out" style="width:100%;height:300px;
       font-family:ui-monospace,Consolas,monospace"></textarea></div>
  <div style="padding:12px 16px;border-top:1px solid #e3e4e8;text-align:right">
    <button id="dl">下载 JSON</button> <button id="cl" class="p">关闭</button></div>
</dialog>
<script>
const DATA = __DATA__;
let state = {names:{}, exclude:{}, note:{}};
try { const s = localStorage.getItem('people-review'); if (s) state = Object.assign(state, JSON.parse(s)); } catch(e){}
const save = () => localStorage.setItem('people-review', JSON.stringify(state));
const esc = s => (s||'').replace(/[<>&"]/g, c => ({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[c]));

function attrLine(attrs){
  if(!attrs) return '';
  const vals = Object.values(attrs);
  const pick = f => { const c={}; vals.forEach(v=>{ const x=(v[f]||'').trim(); if(x) c[x]=(c[x]||0)+1; });
    const e=Object.entries(c).sort((a,b)=>b[1]-a[1]); return e.length?e[0][0]:''; };
  const parts=[['发',pick('hair')],['瞳',pick('eyes')],['饰',pick('wear')],
               ['耳',pick('ears')],['配',pick('acc')],['特',pick('mark')]];
  return parts.filter(p=>p[1] && p[1]!=='不清').map(p=>p[0]+':'+p[1]).join('　');
}
function thumbHtml(cid, f){
  const out = (state.exclude[cid]||[]).includes(f);
  return '<div class="thumb'+(out?' out':'')+'"><img src="../'+f+'" loading="lazy">'+
         '<button class="x" data-c="'+cid+'" data-f="'+f+'">✕</button></div>';
}
function renderPeople(){
  document.getElementById('people').innerHTML = DATA.people.map(p =>
    '<div class="card"><h2>'+esc(p.name)+' <span class="tag ok">'+p.n+' 张</span></h2>'+
    '<div class="meta">覆盖 '+p.pages.length+' 页：'+p.pages.slice(0,40).map(x=>'p'+x).join(' ')+'</div>'+
    '<div class="grid">'+p.files.map(f=>'<div class="thumb"><img src="../'+f+'" loading="lazy"></div>').join('')+
    '</div></div>').join('');
}
function renderList(){
  const q = document.getElementById('q').value.trim();
  const items = DATA.clusters.filter(c => !q || (c.id+' '+c.desc+' '+(state.names[c.id]||'')).toLowerCase().includes(q.toLowerCase()));
  document.getElementById('list').innerHTML = items.map(c =>
    '<div class="card"><h2>'+c.id+' <span class="tag">'+c.n+' 张</span>'+
    '<span class="tag">'+c.pages.length+' 页</span><span class="tag">一致性 '+c.cons+'</span></h2>'+
    '<div class="meta">'+esc(c.desc)+'</div>'+
    '<div class="meta">'+attrLine(c.attrs)+'</div>'+
    '<div class="meta">页：'+c.pages.slice(0,30).map(x=>'p'+x).join(' ')+'</div>'+
    '<div class="grid">'+c.files.map(f=>thumbHtml(c.id,f)).join('')+'</div>'+
    '<input class="name" data-c="'+c.id+'" placeholder="这个名字是谁？（留空=还没认出）" value="'+esc(state.names[c.id]||'')+'">'+
    '</div>').join('');
  bind();
  document.getElementById('stat').textContent = '待命名 '+DATA.clusters.length+' 簇 ｜ 已填 '+
     Object.keys(state.names).filter(k=>state.names[k]).length+' 个 ｜ 标记剔除 '+
     Object.values(state.exclude).reduce((a,b)=>a+b.length,0)+' 张';
}
function bind(){
  document.querySelectorAll('input.name').forEach(i=>{
    i.oninput = ()=>{ state.names[i.dataset.c]=i.value.trim(); save(); renderList(); };
  });
  document.querySelectorAll('button.x').forEach(b=>{
    b.onclick = ()=>{
      const c=b.dataset.c, f=b.dataset.f; const a=state.exclude[c]||(state.exclude[c]=[]);
      const k=a.indexOf(f); if(k>=0) a.splice(k,1); else a.push(f);
      if(!a.length) delete state.exclude[c]; save(); renderList();
    };
  });
}
document.getElementById('q').oninput = renderList;
document.getElementById('exp').onclick = ()=>{
  const names={}; for(const k in state.names) if(state.names[k]) names[k]=state.names[k];
  document.getElementById('out').value = JSON.stringify({names, exclude:state.exclude}, null, 1);
  document.getElementById('dlg').showModal();
};
document.getElementById('cl').onclick = ()=>document.getElementById('dlg').close();
document.getElementById('dl').onclick = ()=>{
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([document.getElementById('out').value],{type:'application/json'}));
  a.download='命名结果.json'; a.click();
};
renderPeople(); renderList();
</script></body></html>"""

html = TPL.replace('__DATA__', json.dumps(payload, ensure_ascii=False))
out = 'chars/人物核对台.html'
io.open(out, 'w', encoding='utf-8').write(html)
print('生成 %s（%.1f KB）：待命名簇 %d，已命名 %d 人'
      % (out, os.path.getsize(out) / 1024, len(items), len(people)))
