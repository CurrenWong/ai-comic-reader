# -*- coding: utf-8 -*-
"""生成 chars/剔除核对页.html：列出四人集合里的离群头图，勾选剔除后导出。

数据：data/tmp/outliers_emb.json（由 tools/util/outliers_emb.py 生成）
导出：{"exclude": {"无限": ["chars/...jpg", ...]}}  → 交给 apply_review.py 回写
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

out = json.load(open('data/tmp/outliers_emb.json', encoding='utf-8'))
ORDER = ['老君', '无限', '玄离', '清凝']
payload = {p: out.get(p, []) for p in ORDER}

TPL = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>离群剔除核对</title>
<style>
*{box-sizing:border-box}
body{margin:0;font:14px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
     background:#f6f7f9;color:#1f2328}
header{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid #e3e4e8;
       padding:10px 16px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
h1{font-size:15px;margin:0}
input[type=search]{padding:6px 10px;border:1px solid #e3e4e8;border-radius:6px;width:200px}
button{padding:6px 12px;border:1px solid #e3e4e8;background:#fff;border-radius:6px;cursor:pointer}
button.p{background:#2563eb;color:#fff;border-color:#2563eb}
.card{background:#fff;border:1px solid #e3e4e8;border-radius:10px;padding:14px;margin:0 16px 14px}
.card h2{font-size:16px;margin:0 0 6px}
.meta{color:#6b7280;font-size:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:8px;margin-top:10px}
.thumb{position:relative;border:1px solid #e3e4e8;border-radius:6px;overflow:hidden;
       background:#fafafa;cursor:pointer}
.thumb img{width:100%;aspect-ratio:3/4;object-fit:cover;display:block}
.thumb.out{opacity:.28;filter:grayscale(1)}
.thumb .x{position:absolute;top:2px;right:2px;background:rgba(220,38,38,.92);color:#fff;
          border:0;border-radius:4px;font-size:11px;padding:0 6px;cursor:pointer}
.thumb .cap{font-size:11px;color:#6b7280;padding:2px 4px;background:#fff}
.tag{display:inline-block;background:#eef2ff;color:#3730a3;border-radius:999px;
     padding:1px 9px;font-size:12px;margin-right:6px}
dialog{border:0;border-radius:10px;padding:0;width:min(720px,92vw)}
</style></head><body>
<header>
  <h1>离群剔除核对</h1>
  <input type="search" id="q" placeholder="搜页码 / 描述">
  <button id="all">全部标记</button>
  <button id="none">全部取消</button>
  <button id="exp" class="p">导出剔除清单</button>
  <span class="meta" id="stat"></span>
</header>
<section id="list"></section>
<dialog id="dlg">
  <div style="padding:12px 16px;border-bottom:1px solid #e3e4e8;font-weight:600">导出结果</div>
  <div style="padding:12px 16px"><textarea id="out" style="width:100%;height:300px;
       font-family:ui-monospace,Consolas,monospace"></textarea></div>
  <div style="padding:12px 16px;border-top:1px solid #e3e4e8;text-align:right">
    <button id="dl">下载 JSON</button> <button id="cl" class="p">关闭</button></div>
</dialog>
<script>
const DATA = __DATA__;
let mark = {};
try { const s = localStorage.getItem('outlier-drop'); if (s) mark = JSON.parse(s); } catch(e){}
const save = () => localStorage.setItem('outlier-drop', JSON.stringify(mark));
const esc = s => (s||'').replace(/[<>&"]/g, c => ({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[c]));
function allFiles(){ const a=[]; for(const p in DATA) (mark[p]||[]).forEach(f=>a.push(f)); return a; }

function card(p, list){
  const n = (mark[p]||[]).length;
  return '<div class="card"><h2>'+p+' <span class="tag">'+list.length+' 张离群</span>'+
    (n?'<span class="tag" style="background:#fee2e2;color:#991b1b">已勾 '+n+'</span>':'')+'</h2>'+
    '<div class="meta">相似度越低越可疑。点图 = 标记剔除（灰掉）。</div>'+
    '<div class="grid">'+list.map(b=>{
      const on = (mark[p]||[]).includes(b.file);
      return '<div class="thumb'+(on?' out':'')+'" data-p="'+p+'" data-f="'+esc(b.file)+'">'+
        '<img src="../'+esc(b.file)+'" loading="lazy">'+
        '<div class="cap">p'+b.page+' · '+b.sim+'<br>'+esc((b.desc||'').slice(0,18))+'</div>'+
        '<button class="x" data-p="'+p+'" data-f="'+esc(b.file)+'">✕</button></div>';
    }).join('')+'</div></div>';
}
function render(){
  const q = document.getElementById('q').value.trim();
  document.getElementById('list').innerHTML = Object.keys(DATA).map(p =>
    card(p, DATA[p].filter(b => !q || (('p'+b.page)+' '+(b.desc||'')).includes(q)))).join('');
  document.querySelectorAll('.thumb').forEach(t=>{
    t.onclick = e => { if(e.target.classList.contains('x')) return; toggle(t.dataset.p, t.dataset.f); };
  });
  document.querySelectorAll('button.x').forEach(b=>{
    b.onclick = e => { e.stopPropagation(); toggle(b.dataset.p, b.dataset.f); };
  });
  document.getElementById('stat').textContent = '已标记剔除 '+allFiles().length+' 张';
}
function toggle(p,f){
  const a = mark[p] || (mark[p]=[]);
  const k = a.indexOf(f); if(k>=0) a.splice(k,1); else a.push(f);
  if(!a.length) delete mark[p];
  save(); render();
}
document.getElementById('q').oninput = render;
document.getElementById('all').onclick = ()=>{
  for(const p in DATA) mark[p] = DATA[p].map(b=>b.file);
  save(); render();
};
document.getElementById('none').onclick = ()=>{ mark={}; save(); render(); };
document.getElementById('exp').onclick = ()=>{
  const ex={}; for(const p in mark) if(mark[p]&&mark[p].length) ex[p]=mark[p];
  document.getElementById('out').value = JSON.stringify({exclude:ex}, null, 1);
  document.getElementById('dlg').showModal();
};
document.getElementById('cl').onclick = ()=>document.getElementById('dlg').close();
document.getElementById('dl').onclick = ()=>{
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([document.getElementById('out').value],{type:'application/json'}));
  a.download='剔除清单.json'; a.click();
};
render();
</script></body></html>"""

html = TPL.replace('__DATA__', json.dumps(payload, ensure_ascii=False))
io.open('chars/剔除核对页.html', 'w', encoding='utf-8').write(html)
tot = sum(len(v) for v in payload.values())
print('生成 chars/剔除核对页.html（%.1f KB）：离群 %d 张'
      % (os.path.getsize('chars/剔除核对页.html') / 1024, tot))
