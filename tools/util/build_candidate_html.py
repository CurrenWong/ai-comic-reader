# -*- coding: utf-8 -*-
"""生成 chars/待命名候选.html：80 个待命名簇的自动候选 + 人工确认。

数据：data/tmp/candidates_v4.json
导出：{"names": {"K001": "清凝", ...}}  → 交给 tools/util/apply_candidates.py 回写
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'pipeline'))
os.chdir(ROOT)

D = json.load(open('data/tmp/candidates_v4.json', encoding='utf-8'))
cands = D['candidates']
PEOPLE = ['老君', '无限', '玄离', '清凝']

TPL = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>待命名候选</title>
<style>
*{box-sizing:border-box}
body{margin:0;font:14px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
     background:#f6f7f9;color:#1f2328}
header{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid #e3e4e8;
       padding:10px 16px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
h1{font-size:15px;margin:0}
input[type=search],select{padding:6px 10px;border:1px solid #e3e4e8;border-radius:6px}
button{padding:6px 12px;border:1px solid #e3e4e8;background:#fff;border-radius:6px;cursor:pointer}
button.p{background:#2563eb;color:#fff;border-color:#2563eb}
.card{background:#fff;border:1px solid #e3e4e8;border-radius:10px;padding:14px;margin:0 16px 14px}
.card h2{font-size:15px;margin:0 0 6px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.meta{color:#6b7280;font-size:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(96px,1fr));gap:8px;margin-top:10px}
.thumb{border:1px solid #e3e4e8;border-radius:6px;overflow:hidden;background:#fafafa}
.thumb img{width:100%;aspect-ratio:3/4;object-fit:cover;display:block}
.chip{display:inline-block;background:#eef2ff;color:#3730a3;border-radius:999px;
      padding:1px 9px;font-size:12px;margin:2px 4px 0 0}
.chip.g{background:#dcfce7;color:#166534}
.chip.y{background:#fef3c7;color:#92400e}
.chip.r{background:#fee2e2;color:#991b1b}
.bars{margin-top:8px}
.bar{display:flex;align-items:center;gap:6px;font-size:12px;margin:2px 0}
.bar .t{width:42px;color:#374151}
.bar .g2{flex:1;background:#eef0f3;border-radius:4px;height:12px;overflow:hidden}
.bar .f{height:100%;background:#93c5fd}
.bar .f.top{background:#2563eb}
.bar .v{width:44px;text-align:right;color:#6b7280}
.pick{margin-top:8px;display:flex;gap:8px;align-items:center}
.pick select{min-width:140px}
dialog{border:0;border-radius:10px;padding:0;width:min(720px,92vw)}
</style></head><body>
<header>
  <h1>待命名候选</h1>
  <input type="search" id="q" placeholder="搜簇号 / 描述">
  <select id="conf">
    <option value="">全部置信度</option>
    <option value="高">仅高置信</option>
    <option value="中">仅中置信</option>
    <option value="低">仅低置信</option>
  </select>
  <button id="auto">全部采纳首选</button>
  <button id="none">全部清空</button>
  <button id="exp" class="p">导出命名结果</button>
  <span class="meta" id="stat"></span>
</header>
<div id="summary" class="meta" style="padding:8px 16px"></div>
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
const PEOPLE = __PEOPLE__;
let pick = {};
try { const s = localStorage.getItem('cand-names'); if (s) pick = JSON.parse(s); } catch(e){}
const save = () => localStorage.setItem('cand-names', JSON.stringify(pick));
const esc = s => (s||'').replace(/[<>&"]/g, c => ({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;'}[c]));
const opts = (sel) => '<option value="">（不是这四人/待定）</option>' +
  PEOPLE.map(p=>'<option value="'+p+'"'+(sel===p?' selected':'')+'>'+p+'</option>').join('');

function card(c){
  const max = Math.max(...PEOPLE.map(p=>c.scores[p]));
  const bars = PEOPLE.map(p=>{
    const w = max>0 ? (c.scores[p]/max*100) : 0;
    const top = p===c.top;
    return '<div class="bar"><span class="t">'+p+'</span>'+
      '<span class="g2"><span class="f'+(top?' top':'')+'" style="display:block;width:'+w.toFixed(0)+'%"></span></span>'+
      '<span class="v">'+c.scores[p].toFixed(2)+'</span></div>';
  }).join('');
  const confCls = c.conf==='高'?'g':(c.conf==='中'?'y':'r');
  const chips = [];
  for(const k in c.prof){
    const v = (c.prof[k]||[]).filter(Boolean);
    if(v.length) chips.push('<span class="chip">'+k+' '+v.slice(0,2).join('/')+'</span>');
  }
  return '<div class="card"><h2>'+c.id+
    ' <span class="chip">'+c.n+' 张</span><span class="chip">'+c.pages+' 页</span>'+
    '<span class="chip '+confCls+'">'+c.conf+'置信 · 首选 '+c.top+' '+c.top_score.toFixed(2)+'</span>'+
    '<span class="chip">次选 '+c.second+' '+c.scores[c.second].toFixed(2)+'（差 '+c.margin.toFixed(2)+'）</span></h2>'+
    '<div class="meta">'+esc(c.desc)+'</div><div>'+chips.join('')+'</div>'+
    '<div class="bars">'+bars+'</div>'+
    '<div class="grid">'+c.files.map(f=>'<div class="thumb"><img src="../'+esc(f)+'" loading="lazy"></div>').join('')+'</div>'+
    '<div class="pick"><b>归为</b><select data-c="'+c.id+'">'+opts(pick[c.id])+'</select>'+
    '<span class="meta">留一准确率 '+LOO+' · 首选正确率约 '+c.conf+'</span></div></div>';
}
function render(){
  const q = document.getElementById('q').value.trim();
  const cf = document.getElementById('conf').value;
  const items = DATA.filter(c => (!q || (c.id+' '+c.desc).includes(q)) && (!cf || c.conf===cf));
  document.getElementById('list').innerHTML = items.map(card).join('');
  document.querySelectorAll('select[data-c]').forEach(s=>{
    s.onchange = ()=>{ pick[s.dataset.c]=s.value; save(); render(); };
  });
  const n = Object.keys(pick).filter(k=>pick[k]).length;
  document.getElementById('stat').textContent = '共 '+DATA.length+' 簇 ｜ 已选 '+n;
  document.getElementById('summary').innerHTML =
    '按「留一验证」的口径，这套自动候选整体准确率 <b>'+LOO+'</b>；'+
    '「低置信」的簇基本是无限/老君难分对，建议人工过一遍。';
}
document.getElementById('q').oninput = render;
document.getElementById('conf').onchange = render;
document.getElementById('auto').onclick = ()=>{
  DATA.forEach(c=>{ pick[c.id]=c.top; }); save(); render();
};
document.getElementById('none').onclick = ()=>{ pick={}; save(); render(); };
document.getElementById('exp').onclick = ()=>{
  const names={}; for(const k in pick) if(pick[k]) names[k]=pick[k];
  document.getElementById('out').value = JSON.stringify({names}, null, 1);
  document.getElementById('dlg').showModal();
};
document.getElementById('cl').onclick = ()=>document.getElementById('dlg').close();
document.getElementById('dl').onclick = ()=>{
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([document.getElementById('out').value],{type:'application/json'}));
  a.download='候选命名结果.json'; a.click();
};
render();
</script></body></html>"""

html = (TPL.replace('__DATA__', json.dumps(cands, ensure_ascii=False))
       .replace('__PEOPLE__', json.dumps(PEOPLE, ensure_ascii=False))
       .replace('LOO', '%.1f%%' % (D.get('loo_acc', 0) * 100)))
out = 'chars/待命名候选.html'
io.open(out, 'w', encoding='utf-8').write(html)
print('生成 %s（%.1f KB）：%d 个候选，留一准确率 %.1f%%'
      % (out, os.path.getsize(out) / 1024, len(cands), D.get('loo_acc', 0) * 100))
