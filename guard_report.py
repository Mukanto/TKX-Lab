"""Offline single-response loss explorer. Embed only numeric timing data."""
import json


def render(report, deadlines, arrivals):
    data = json.dumps([report, deadlines, arrivals], allow_nan=False, separators=(",", ":"))
    return HTML.replace("__PAYLOAD__", data.replace("<", r"\u003c"))


HTML = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TKX · Polling under a lost reply</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f4ef;color:#172d32;font:16px/1.5 system-ui,sans-serif}
main{margin:auto;max-width:1120px;padding:32px 4% 64px}header,section{border-radius:16px;margin:18px 0;padding:clamp(16px,3vw,32px)}
header{color:#f9fbf7;background:#112f36}section{background:white;border:1px solid #dde4dd}
h1,h2,p{margin:0 0 12px}h1{font-size:clamp(24px,4vw,42px);line-height:1.16;letter-spacing:-.035em}
h2{font-size:22px;letter-spacing:-.02em}p{max-width:86ch}small,.muted{color:#526462}
.eyebrow{font:700 12px monospace;letter-spacing:.1em;text-transform:uppercase}
.flex{display:flex;gap:16px;align-items:center;justify-content:space-between;flex-wrap:wrap}
header .flex{border-top:1px solid #476064;padding-top:18px;margin-top:22px;justify-content:flex-start;gap:24px 8%}
header b{display:block;font-size:28px;color:#a7edcd}header .bad{color:#ffb99c}
label{display:grid;gap:6px;font-weight:600}select,button{font:inherit;border:1px solid #a9b8b1;background:#fff;padding:8px 11px;border-radius:8px;color:inherit;max-width:100%}
button{background:#136c60;color:white;border:0;cursor:pointer}select{font-weight:400}
#summary{margin:16px 0 0;padding:12px;background:#f2f6f4;border-radius:8px;font-variant-numeric:tabular-nums}
.scroll{overflow:auto;max-height:420px}table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}
td,th{padding:9px 12px;text-align:right;border-bottom:1px solid #e4eae6}th{position:sticky;top:0;background:#f0f4f1}td:first-child,th:first-child{text-align:left}
.bad{color:#a23212}.ok{color:#036057}.lost{background:#fff2dc}
svg{width:100%;display:block;min-width:570px}details{margin-top:14px}summary{cursor:pointer;font-weight:600}
#reason{padding:12px 0 0;font-weight:500}footer{overflow-wrap:anywhere;font-size:14px;color:#526462}
@media(max-width:560px){main{padding:14px 3%}label,select{width:100%}}
</style>
<main>
<div class="flex eyebrow"><span>TKX / LAB &nbsp; · &nbsp; POLLING</span><span>Offline replay &nbsp; / &nbsp; One lost reply</span></div>
<header>
<h1 id="title"></h1><p id="contract"></p>
<div class="flex" id="metrics"></div>
</header>
<noscript>Enable local JavaScript to inspect this report or open Guard.json.</noscript>
<section>
<h2>Can fewer calls meet the same limit?</h2>
<p id="diagnosis"></p><p id="bound"></p><p id="proof" class="muted"></p>
<details><summary>Inspect the lower bound and fixed schedule</summary><p id="pivots"></p></details>
</section>
<section>
<h2>Remove a reply and follow the retry</h2>
<p class="muted">The cache starts empty. The first deadline must pass on the intact path. Losing the first reply leaves it unprotected. All later deadlines count on every path.</p>
<div class="flex">
<label>Polling rule<select id="rule"></select></label>
<label>Delete reply<select id="drop"></select></label>
<button id="worst">Show worst age</button>
</div>
<div id="summary" aria-live="polite"></div>
<div class="scroll" id="plot"></div>
<small>Measurement age in seconds by deadline · Teal bars are within limit · Red marks a miss · Dots mark calls · Amber dots mark a deletion · Gray marks an unscored deadline</small>
<div id="reason"></div>
<details><summary>Inspect each decision</summary>
<div class="scroll"><table><thead><tr><th>Slot</th><th>Action</th><th>Age if no update</th><th>Final age</th><th>Check</th></tr></thead><tbody id="steps"></tbody></table></div>
</details>
</section>
<section>
<h2>Compare the full stress tests</h2>
<p class="muted">Each row includes the intact run and every single loss. Age and cost peaks may occur on different paths. Every periodic plan calls in slot 1, then follows its zero-based offset.</p>
<div class="scroll"><table><thead><tr><th>Rule</th><th>Peak age</th><th>At slot</th><th>Lost reply</th><th>Most calls</th><th>At-risk deadlines</th><th>Verdict</th></tr></thead>
<tbody id="plans"></tbody></table></div>
</section>
<footer>Replay assumes retained responses and timing stay the same. This does not test outages, a second loss or future traffic. No live schedule was changed. The age limit is supplied by the operator.<br>Trace SHA-256 · <span id="hash"></span></footer>
</main>
<script type="application/json" id="data">__PAYLOAD__</script>
<script>
const el=id=>document.getElementById(id), [r,ends,offers]=JSON.parse(el("data").textContent)
const g=r.guard, fixed=r.minimum_fixed, plans=[g,r.expiry,...r.fixed]
const names=["One-slot reserve","Wait until expiry",...r.fixed.map(p=>(r.step*p.stride)+"s · offset "+p.phase)]
const sec=a=>a===null?"Empty":Number(a.toFixed(4))+"s"
const mark=(label,value,ok=true)=>'<div>'+label+'<b class="'+(ok?'':'bad')+'">'+value+'</b></div>'
el("title").textContent=g.passed?"Within budget on this trace":"Block this polling change"
el("contract").textContent=r.slots+" decisions every "+sec(r.step)+" · Age limit "+sec(r.max_age)+" · Budget "+r.budget+" calls · One-slot reserve"
el("metrics").innerHTML=mark("Calls with no loss",g.calls.length)+mark("Most calls",g.max_calls,g.budget_ok)+mark("Peak scored age",sec(g.worst_age),g.age_ok)+mark("Minimum call reduction",((1-g.max_calls/r.slots)*100).toFixed(1)+"%")
el("diagnosis").textContent={
  TRACE_LIMIT:"Check publication timing and delivery. More calls on this grid cannot fix the failure.",
  BUDGET_FLOOR:"The budget is too small even for a policy that matches the lower bound.",
  RULE_AGE:"Inspect the lost reply below. Full polling can meet this age limit.",
  RULE_COST:"The reserve meets the age limit but needs more calls than allowed.",
  PASS:"Check additional traces before changing a live schedule."
}[r.reason]
el("bound").textContent=!fixed.calls?"Even full polling cannot cover deadline "+fixed.impossible_at+" under this contract.":
  (g.age_ok?"The rule uses at most "+g.max_calls+" calls. ":"The rule misses the age limit. ")+"The best fixed schedule needs "+fixed.calls.length+" calls, even with hindsight."
el("proof").textContent=!fixed.calls?"Inspect the dense schedule before adjusting the budget.":
  (r.certified_minimum?"Proven minimum on this trace. ":"")+ "Any policy meeting the contract must allow at least "+r.adaptive_floor+" calls in the worst case."
el("pivots").textContent=(r.minimum_intact.pivots?"No reply can cover two of the deadlines numbered "+r.minimum_intact.pivots.join(", ")+". Each needs one useful call. Losing a required reply costs at least one extra call. ":"The intact run is infeasible. ")+(fixed.calls?"One minimum fixed plan uses slots "+fixed.calls.join(", ")+".":"")
el("hash").textContent=r.sha256
el("plans").innerHTML=plans.map((p,i)=>'<tr><td>'+names[i]+'</td><td>'+sec(p.worst_age)+'</td><td>'+p.deadline+'</td><td>'+(p.lost_reply||"—")+'</td><td>'+p.max_calls+'</td><td>'+p.failing_deadlines.length+'</td><td class="'+(p.passed?'ok':'bad')+'">'+(p.passed?'Pass':'Block')+'</td></tr>').join("")
el("rule").innerHTML=names.map((n,i)=>'<option value="'+i+'">'+n+'</option>').join("")
function simulate(p,lost){
 let newest=null, count=0, misses=0, pending=new Map(), steps=[]
 for(let i=0;i<ends.length;i++){
   const before=newest===null?null:ends[i]-newest
   const call=p.stride?(i===0||i%p.stride===p.phase):(before===null||before>r.max_age-p.reserve)
   if(call){
     count++
     if(offers[i]&&lost!==i+1){
       const [due,m]=offers[i]
       pending.set(due,Math.max(m,pending.get(due)??-Infinity))
     }
   }
   if(pending.has(i)) newest=Math.max(newest??-Infinity,pending.get(i))
   const age=newest===null?null:ends[i]-newest
   const excluded=i===0&&lost!==0, fail=!excluded&&(age===null||age>r.max_age)
   misses+=Number(fail)
   steps.push({call,before,age,fail,excluded})
 }
 return {steps,count,misses}
}
function show(){
 const p=plans[+el("rule").value], lost=+el("drop").value
 const {steps,count,misses}=simulate(p,lost)
 el("summary").textContent=count+" calls · "+misses+" missed deadlines · "+(count<=r.budget?"Within call budget":"Over call budget")
 const top=steps.reduce((m,x)=>Math.max(m,x.age??0),Math.max(1,r.max_age))
 const dx=920/r.slots, y=v=>158-130*(v/top)
 let svg='<svg viewBox="0 0 960 200" role="img" aria-label="Measurement ages and request slots">'
 let rows=""
 steps.forEach((x,i)=>{
   const dropped=lost===i+1, c=x.fail?"#b63b23":"#167c6b"
   const left=20+i*dx, h=y(x.age??top)
   svg+='<rect fill="'+(x.excluded?"#ccc":c)+'" x="'+left+'" y="'+h+'" width="'+dx*.85+'" height="'+Math.max(1,158-h)+'"><title>Slot '+(i+1)+' · '+sec(x.age)+'</title></rect>'
   if(x.call)svg+='<circle fill="'+(dropped?"#ce871d":c)+'" cx="'+(left+dx*.42)+'" cy="168" r="'+Math.min(4,dx*.4)+'"/>'
   if(i%Math.ceil(r.slots/12)===0) svg+='<text x="'+left+'" y="190" font-size="13">'+(i+1)+'</text>'
   rows+='<tr class="'+(dropped?'lost':'')+'"><td>'+(i+1)+'</td><td>'+(dropped?"Reply lost":x.call?"Poll":"Skip")+'</td><td>'+sec(x.before)+'</td><td>'+sec(x.age)+'</td><td class="'+(x.fail?'bad':'ok')+'">'+(x.excluded?'Unscored':x.fail?'Miss':'OK')+'</td></tr>'
 })
 el("plot").innerHTML=svg+'<path stroke="#a23212" stroke-dasharray="6 3" d="M12 '+y(r.max_age)+'h936"/><text x="20" y="18" font-size="13">Limit '+sec(r.max_age)+'</text></svg>'
 el("steps").innerHTML=rows
 const first=steps.findIndex(x=>x.fail), retry=steps.findIndex((x,i)=>i>=lost&&x.call)
 el("reason").textContent=(first<0?"All scored deadlines covered.":"First miss at slot "+(first+1)+" ("+sec(steps[first].age)+").")+(lost?" Reply "+lost+" lost. "+(retry<0?"No later request.":"Next request at slot "+(retry+1)+"."):"")
}
function reset(){
 const p=plans[+el("rule").value]
 el("drop").innerHTML='<option value="0">None</option>'+simulate(p,0).steps.map((s,i)=>s.call&&offers[i]?'<option value="'+(i+1)+'">Slot '+(i+1)+'</option>':'').join("")
 el("drop").value="0"
 show()
}
el("rule").value="0"
el("rule").onchange=reset
el("drop").onchange=show
el("worst").onclick=()=>{el("drop").value=String(plans[+el("rule").value].lost_reply||0);show()}
reset()
</script></html>"""
