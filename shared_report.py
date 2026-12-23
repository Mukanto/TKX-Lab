"""Standalone report with no network requests or raw item identifiers."""
import json


def render(result):
    return HTML.replace("__REPORT__", json.dumps(result, allow_nan=False).replace("<", r"\u003c"))


HTML = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Shared feed audit • TKX Lab</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#1a3438;background:#f2f4ef;font:16px/1.52 system-ui,sans-serif;
font-variant-numeric:tabular-nums}main{max-width:1140px;margin:auto;padding:3% 4% 64px}
header,section{background:white;padding:clamp(16px,3.5vw,36px);margin:18px 0;border:1px solid #dce3df;border-radius:16px}
header{background:#11343b;color:#fcfff9}h1,h2,p{margin:0 0 12px}h1{font-size:clamp(26px,4vw,42px);line-height:1.14;letter-spacing:-.035em}
h2{line-height:1.25;font-size:23px}p{max-width:88ch}.sub,small,footer{color:#526462}
.flex{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px}
.kicker{font:700 12px monospace;letter-spacing:.09em;text-transform:uppercase}
#metrics{border-top:1px solid #517275;padding-top:14px;margin-top:20px;gap:14px}
#metrics b{display:block;font-size:26px;color:#a8ead2}#metrics .warn{color:#ffc294}
.pill{border-radius:8px;margin:12px 0;background:#eef4ef;padding:12px 16px}
button{border-radius:8px;padding:10px 14px;border:none;color:#144449;background:#e7f1ec;font:inherit;cursor:pointer}
button[aria-pressed=true]{color:white;background:#156b62}button:focus-visible,input:focus-visible{outline:3px solid #f0a654}
label{font-weight:600}input{accent-color:#156b62;width:100%}
output{color:#146b61;font-size:24px;font-weight:700}
.scroll{overflow:auto;max-height:460px}table{border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap}
th,td{text-align:right;padding:9px;border-bottom:1px solid #dee8e1}th{position:sticky;top:0;background:#f1f5f2}
th:first-child,td:first-child{text-align:left}.bad{color:#ac3a1e}.good{color:#11695e}.bar{width:32%;min-width:120px}
.bar span{display:block;float:left;height:13px}i{display:inline-block;width:12px;height:12px;border-radius:2px}
.old{background:#668494}.added{background:#dd6236}.key{font-size:14px;margin:14px 0}
#plot{display:flex;gap:4px;align-items:end;padding:8px 0 2px;height:146px}
#plot div{flex:1;border-radius:4px 4px 0 0;background:#86b1a9;min-height:3px}
#plot .active{background:#103e42}
summary{cursor:pointer;font-weight:600}details{margin:16px 0}footer{font-size:13px;overflow-wrap:anywhere}
</style>
<main>
<div class="flex kicker"><span>TKX / LAB &nbsp; · &nbsp; Shared feed audit</span><span>Offline replay &nbsp; / &nbsp; one lost reply</span></div>
<noscript>Open Shared.json to inspect the results without JavaScript.</noscript>
<header><h1 id="title"></h1><p id="contract"></p><div id="metrics" class="flex"></div></header>
<section>
<h2>What changed when the client skipped calls?</h2>
<p class="sub">A cell represents one item at one deadline. Count it as stale if the cache is empty or the last report exceeds the age limit. Both clients face the same missing reply.</p>
<div><button id="normal">No loss</button> <button id="worst">Most additional stale cells</button></div>
<div id="path" class="pill" aria-live="polite"></div>
<div class="key"><i class="old"></i> Already stale with every call &nbsp; <i class="added"></i> Additional stale cells after skipping calls</div>
<div class="scroll"><table><thead><tr><th>Slot</th><th>Action</th><th>File</th><th>Already stale</th><th>Added</th><th class="bar">Stale items</th></tr></thead><tbody id="timeline"></tbody></table></div>
<small>Both clients start empty. If a reply is removed, deadline 1 remains visible but is unscored. Bar lengths use the largest stale count in the displayed path.</small>
<details><summary>Inspect individual items</summary>
<p class="sub">Each row follows one item in cohort order. F means fresh, S already stale and A newly stale after skipping requests. A dash marks the unscored first deadline.</p>
<label><input id="affected" type="checkbox" style="width:auto"> Show only items with additional misses</label>
<div class="scroll"><table><thead><tr><th>Item</th><th>Already stale</th><th>Added</th><th>Deadlines in order</th></tr></thead><tbody id="items"></tbody></table></div></details>
</section>
<section>
<h2>What is the cost of a smaller budget?</h2>
<p class="sub">Each fixed plan chooses all request slots in advance. It can use hindsight here. The objective is to preserve the cells that dense polling kept fresh, even under a single loss.</p>
<div id="search">
<label><input type="checkbox" id="startup" style="width:auto"> Require both startup calls</label>
<p class="sub">The unrestricted calculation can skip the first request entirely. Requiring slots 1 and 2 gives the client a second chance if the first reply is lost.</p>
<div class="flex"><label for="budget">Maximum number of calls</label><output id="count" for="budget"></output></div>
<div id="plot" aria-hidden="true"></div>
<input id="budget" type="range" min="0" step="1">
<div class="flex sub"><span>0 calls</span><small>Height shows worst additional stale cells</small><span id="max"></span></div>
<div id="score" class="pill" aria-live="polite"></div>
<p id="slots"></p>
</div>
<p id="floor"></p>
<details><summary>Which requests are indispensable?</summary>
<p class="sub">Each example gives a cell that would lose freshness if that request were skipped. Where needed, the same additional reply is erased on both paths. Item numbers follow the supplied cohort order.</p>
<div class="scroll"><table><thead><tr><th>Required slot</th><th>Cells relying on it</th><th>Unique without loss</th><th>Item</th><th>Deadline</th><th>Other lost reply</th></tr></thead><tbody id="required"></tbody></table></div></details>
</section>
<footer id="note"></footer>
</main>
<script type="application/json" id="data">__REPORT__</script>
<script>
const el=id=>document.getElementById(id), r=JSON.parse(el("data").textContent)
const metric=(title,value,warn)=>'<div>'+title+'<b class="'+(warn?'warn':'')+'">'+value+'</b></div>'
el("title").textContent=r.passed?"Both clocks meet the contract":r.file_result==="PASS"?"The file passes. Some items fail.":"Block the file-based policy"
el("contract").textContent=r.items+" items × "+r.slots+" deadlines · "+r.max_age+"s age limit · Up to "+r.budget+" calls allowed · "+r.step+"s per slot"
el("metrics").innerHTML=metric("File check",r.file_result,r.file_result!=="PASS")+metric("Most calls",r.file_max_calls,r.file_max_calls>r.budget)+metric("Item check",r.dense_at_risk||r.worst.added?"BLOCK":"PASS",r.dense_at_risk||r.worst.added)+metric("Worst added cells",r.worst.added,r.worst.added)
function itemRows(p){
 let rows=""
 p.items.forEach((s,i)=>{
   if(el("affected").checked&&!s.includes("A"))return
   const added=s.split("A").length-1, stale=s.split("S").length-1
   rows+='<tr><td>'+(i+1)+'</td><td>'+stale+'</td><td class="'+(added?'bad':'')+'">'+added+'</td><td><code>'+s.split("").join(" ")+'</code></td></tr>'
 })
 el("items").innerHTML=rows||'<tr><td colspan="4">No additional misses.</td></tr>'
}
function select(worst){
 const p=worst?r.worst:r.intact
 el("normal").setAttribute("aria-pressed",String(!worst))
 el("worst").setAttribute("aria-pressed",String(worst))
 itemRows(p)
 el("affected").onchange=()=>itemRows(p)
 const label=p.lost_reply?"Lost reply "+p.lost_reply:worst?"Worst case includes no loss":"No loss"
 el("path").textContent=label+" · "+p.calls.length+" calls · "+p.dense_stale+" cells already stale · "+p.added+" additional stale cells across "+p.affected_items+" items. "+p.hidden+" stale cells in total coincided with a fresh file."
 const peak=p.timeline.reduce((m,x)=>Math.max(m,x.stale),1)
 el("timeline").innerHTML=p.timeline.map((t,i)=>{
   const action=p.lost_reply===i+1?"Lost":p.calls.includes(i+1)?"Poll":"Skip"
   const mark=p.lost_reply&&i===0?" *":""
   return '<tr><td>'+(i+1)+mark+'</td><td>'+action+'</td><td class="'+(t.file_fresh?'good':'bad')+'">'+(t.file_fresh?'Fresh':'Stale')+'</td><td>'+t.dense_stale+'</td><td class="'+(t.added?'bad':'')+'">'+t.added+'</td><td class="bar"><span class="old" style="width:'+99*t.dense_stale/peak+'%"></span><span class="added" style="width:'+99*t.added/peak+'%"></span></td></tr>'
 }).join("")
}
el("normal").onclick=()=>select(false)
el("worst").onclick=()=>select(true)
select(false)
function explore(){
 const curve=el("startup").checked?r.startup_frontier:r.frontier
 const b=+el("budget").value, p=curve[b]
 el("count").textContent=b+" / "+r.slots
 el("plot").innerHTML=curve.map((v,i)=>v===null?'<div style="visibility:hidden"></div>':'<div class="'+(i===b?'active':'')+'" style="height:'+100*v.worst/Math.max(1,r.frontier[0].worst)+'%" title="'+i+' calls · '+v.worst+' cells"></div>').join("")
 if(!p){
   el("score").textContent="Two startup calls exceed this budget."
   el("slots").textContent=""
   return
 }
 el("score").textContent="Best fixed plan at this budget adds "+p.worst+" stale cells in the worst case and "+p.intact+" without loss."
 el("slots").textContent="Retained slots are "+(p.calls.join(", ")||"none")+". "+(p.example?"Example at deadline "+p.example.deadline+", item "+p.example.item+(p.lost_reply?", with reply "+p.lost_reply+" lost.":", without loss."):"No additional stale cells.")
}
if(r.frontier){
 el("budget").max=String(r.slots)
 el("budget").value=String(r.budget)
 el("budget").oninput=explore
 el("startup").onchange=explore
 el("max").textContent=r.slots+" calls"
 explore()
}else{el("search").hidden=true}
el("floor").textContent=(r.minimum_fixed===null?"The exact search runs on up to 16 slots.":"Preserving every fresh cell takes at least "+r.minimum_fixed+" fixed calls.")+" Individually indispensable requests total "+r.required.length+". Even a policy that retries needs "+r.necessary_intact+" specific calls on the intact path. Dense polling leaves "+r.dense_at_risk+" cells at risk across paths."
el("required").innerHTML=r.required.map(x=>'<tr><td>'+x.slot+'</td><td>'+x.cells+'</td><td>'+x.unique+'</td><td>'+x.item+'</td><td>'+x.deadline+'</td><td>'+(x.lost_reply||"None")+'</td></tr>').join("")
el("note").textContent="The controller uses the file timestamp and a one-slot reserve. The fixed plans are historical comparisons. This audit measures report age, assumes unchanged responses and makes no live changes. Trace SHA-256 · "+r.sha256
</script></html>"""
