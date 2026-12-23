"""Portable weekly reliability audit. No remote resources."""
import json


def weekly_report(data):
    # Keep long per-week records in the companion JSON.
    compact = [{k: v for k, v in panel.items() if k != "rows"} for panel in data]
    return PAGE.replace("__DATA__", json.dumps(compact, allow_nan=False).replace("<", r"\u003c"))


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>TKX · Weekly reliability</title>
<style>
*{box-sizing:border-box}body{margin:0;font:16px/1.55 system-ui,sans-serif;background:#f3f6f3;color:#193c3d}
header{background:#0d3639;color:white;padding:28px 5%}main,header div{max-width:1070px;margin:auto}
main{padding:18px}h1,h2,p{margin:6px 0 12px}h1{font-size:clamp(24px,4vw,38px);letter-spacing:-.03em}h2{font-size:21px}
section{background:white;border:1px solid #dbe4de;padding:clamp(14px,3vw,25px);border-radius:15px;margin:0 0 14px}
label,summary{font-weight:600}select,input,button{font:inherit;max-width:100%;accent-color:#13675d}
select,button{padding:7px;border:1px solid #8dafa9;border-radius:7px;background:white;color:#123839}
button,summary,select{cursor:pointer}.row{display:flex;flex-wrap:wrap;align-items:center;gap:12px 25px}
.row label{display:grid;gap:5px}input{width:220px}#cost{font-variant-numeric:tabular-nums;color:#8c451b}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:10px;margin:14px 0}
.cards div{background:#e4f3eb;padding:15px;border-radius:10px;font-size:14px}.cards b{display:block;font-size:24px}
.scroll{overflow:auto;margin:12px 0}table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}
td,th{white-space:nowrap;padding:9px;border-bottom:1px solid #dce6e2;text-align:right}
td:first-child,th:first-child{text-align:left}th{background:#17484b;color:white}tr:hover{background:#eef6f2}
.hint{background:#fff4dd;padding:14px;border-left:4px solid #ae682b}small{overflow-wrap:anywhere}
.bar{display:grid;grid-template-columns:minmax(90px,150px) 1fr 80px;align-items:center;gap:8px;margin:8px 0}
.track{background:#e5ece9;border-radius:8px;overflow:hidden}.track span{display:block;background:#168374;height:13px}
.bar b{text-align:right}.muted,small{color:#486562}details{margin:12px 0}output{display:block}
</style>
<header><div>TKX / LAB &nbsp; · &nbsp; WEEKLY RELIABILITY
<h1>When should a source recommendation be withheld?</h1>
<label>Panel &nbsp; <select id="panel"></select></label></div></header>
<main>
<section><h2>Does repeated selection predict a top rank?</h2>
<p id="meta" class="muted"></p><p id="warning" class="hint" hidden></p><div id="cards" class="cards"></div><div id="bars"></div>
<p id="verdict" class="hint"></p>
<p>Recurring sources were also selected in both preceding training periods. Each hit means the source
ranked in the later weekly top list. A useful reading can still miss that list.</p>
<div id="groups"></div><p id="omissions" class="muted"></p></section>
<section><h2>What does a wrong recommendation cost?</h2>
<div class="row"><label>Failure definition<select id="target">
<option value="rank">Misses the weekly top list</option>
<option value="benefit">Timely access fails to reduce error</option></select></label>
<label><span>Cost of withholding &nbsp; <output id="cost" style="display:inline"></output></span>
<input id="price" type="range" min="0" max="100" step="1" value="25"></label><button id="reset">Reset</button></div>
<p>A wrong suggestion costs 1. A correct one costs 0. Withholding costs the amount above.
These relative costs have no assigned currency.</p>
<div id="replay" aria-live="polite"></div>
<p>For each period, replay the policy with lowest loss over the three preceding tests.
Each must have at least six usable weeks. Ties favor fewer suggestions. Intervals with insufficient
history contribute to neither the policy nor the paired controls.</p>
<details><summary>All periods · hindsight comparisons</summary><div id="policies"></div>
<p id="ranges"></p><p>These boundaries are rounded. They use all outcomes and cannot validate a new policy.</p></details>
</section>
<section><h2>Why were suggestions withheld?</h2><p>The strict screen requires recurrence, a positive
training gain and membership in the top list with positive gain in both 45-day halves. Each half
needs 540 usable hours. No rejected source is replaced.</p>
<p id="screen" class="hint"></p><div id="checks"></div>
<details><summary>Inspect the training decisions and later coverage</summary><div id="ledger"></div></details></section>
<section><h2>Reading this experiment</h2><p id="attrition"></p>
<p>Simulated 24-hour delay. Each 90-day training window ends four days before testing.
Compare yesterday’s reading with the reading two days ago. R divides the drop in mean absolute error
by the sum of both errors. Two zeros score zero. The list stays fixed through twelve complete weeks.
The last six days of each test are omitted.</p>
<p>Only hours with all sources and both lags count. Sparse training breaks the chain of previous lists.
A dash indicates no estimate. Repeated sources and weeks are dependent. These diagnostics authorize
no automatic intervention.</p><small id="hash"></small></section></main>
<script type="application/json" id="data">__DATA__</script>
<script>
const el=id=>document.getElementById(id), panels=JSON.parse(el("data").textContent);
const safe=x=>String(x).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
const fmt=n=>n==null?"—":n.toFixed(3), pct=n=>n==null?"—":(100*n).toFixed(1)+"%";
const pts=n=>n==null?"—":(100*n).toFixed(1)+" pp";
const table=(head,rows)=>'<div class="scroll"><table><thead><tr>'+head.map(v=>'<th>'+safe(v)+'</th>').join('')+
 '</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(v=>'<td>'+safe(v)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const cards=rows=>rows.map(([k,v])=>'<div>'+k+'<b>'+v+'</b></div>').join('');
const policies=["withhold","accepted","recurring","all"];
const names={all:"Full list",recurring:"Recurring",other:"Other picks",accepted:"Strict screen",withheld:"Withheld by screen",withhold:"Withhold all"};
const denom=n=>n||"—";
function compare(p) {
 const d=p.policies[el("target").value], price=Number(el("price").value);
 el("cost").textContent=(price/100).toFixed(2);
 const value=v=>100*v.errors+price*v.withheld;
 let n=0, total=0, errors=0, issued=0, count=0;
 const choice={};
 d.periods.forEach((period,i)=>{
   const prior=d.periods.slice(Math.max(0,i-3),i);
   if(!period.weeks || prior.length<3 || prior.some(x=>x.weeks<6))return;
   const stats=policies.map(k=>({k,loss:prior.reduce((a,b)=>a+value(b.counts[k]),0),
     issued:prior.reduce((a,b)=>a+b.counts[k].issued,0)}));
   const {k}=stats.sort((a,b)=>a.loss-b.loss||a.issued-b.issued)[0];
   choice[k]=(choice[k]||0)+1;
   n+=period.counts.all.issued; total+=value(period.counts[k]); errors+=period.counts.all.errors;
   issued+=period.counts[k].issued;count++;
 });
 el("replay").innerHTML=n?'<div class="cards">'+cards([["Replay loss",fmt(total/100/n)],["Issue all",fmt(errors/n)],
  ["Withhold all",fmt(price/100)],["Issued",issued+" / "+n]])+'</div><p>'+count+
   (count===1?' paired period. A single period cannot establish reliability. ':' paired periods. ')+'Choices by period count · '+Object.entries(choice).map(([k,v])=>names[k]+" "+v).join(" · ")+'</p>':
  '<p class="hint">Insufficient consecutive history for a paired replay.</p>';
 el("policies").innerHTML=table(["Policy","Issued","Errors","Withheld","Loss per slot"],policies.map(k=>{
   const v=d.counts[k], size=v.issued+v.withheld;
   return [names[k],v.issued,v.errors,v.withheld,size?fmt(value(v)/100/size):"—"]}));
 el("ranges").textContent=d.ranges.map(v=>fmt(v.from)+" to "+fmt(v.to)+" · "+names[v.policy]).join("  /  ");
}
function draw(){
 const p=panels[+el("panel").value], s=p.summary, g=s.groups;
 const warnings=[];
 if(p.archive && p.title==="Melbourne pedestrians")warnings.push("The archive has unequal nominal series lengths. Actual clock alignment is uncertain.");
 if(p.scored_dates.length<p.folds.length/2)warnings.push("Fewer than half the candidate periods are scorable.");
 if(p.scored_dates.length)warnings.push("Scored test starts span "+p.scored_dates[0]+" to "+p.scored_dates[p.scored_dates.length-1]+".");
 el("warning").hidden=warnings.length===0;
 el("warning").textContent=warnings.join(" ");
 el("meta").textContent=p.names.length+" sources · top "+p.budget+" · "+g.all.periods+" scored periods · "+g.all.count+" source-weeks";
 el("cards").innerHTML=cards([["Recurring minus other",pts(s.gap)],["Full list hits",g.all.hits+" / "+denom(g.all.count)],
  ["Positive gains",g.all.positive+" / "+denom(g.all.count)],["Strict coverage",pct(s.coverage)]]);
 el("bars").innerHTML=["recurring","other"].map(k=>{
  const r=g[k], high=r.count?r.hits/r.count:null;
  return '<div class="bar"><span>'+names[k]+'</span><div class="track"><span style="width:'+(100*high)+'%"></span></div><b>'+pct(high)+'</b></div>'}).join('');
 el("verdict").textContent={supported:"Recurring picks had a higher hit rate on this panel.",
  contradicted:"Recurring picks did not beat other picks on this panel.",
  inconclusive:"Insufficient evidence. Each group needs at least three scored periods."}[s.recurrence];
 el("groups").innerHTML=table(["Group","Periods","Slots","Rank hits","Positive R","Mean R","Miss rate","Nonpositive R"],
  ["all","recurring","other","accepted","withheld"].map(k=>{
   const r=g[k];return [names[k],r.periods,r.count,r.hits,r.positive,fmt(r.mean),pct(r.miss_rate),pct(r.nonpositive)]}));
 el("omissions").textContent="Gap after omitting one period at a time · "+(s.leave_one_out?s.leave_one_out.map(pts).join(" to "):"unavailable")+
  " · "+s.undefined_omissions+" undefined comparisons. pp means percentage points.";
 el("screen").textContent=(s.qualified?"This panel met the four screen checks. ":"The screen missed at least one check. ")+
  "It withheld "+g.withheld.hits+" later hits and "+g.withheld.positive+" positive gains. Diagnostic use only.";
 el("checks").innerHTML=table(["Predeclared check","Result"],Object.entries({coverage:"Keep at least 20% of slots",
  periods:"Keep picks in at least three periods",lower_miss:"Lower the miss rate by at least 5 pp",
  no_more_harm:"Do not raise the nonpositive-gain rate"}).map(([k,v])=>[v,s.checks[k]?"Met":"Not met"]));
 el("ledger").innerHTML=table(["Test start","Training hours","Scored weeks","Source","Screen"],
  p.folds.flatMap(f=>(f.labels.length?f.labels:[null]).map(l=>[f.start,f.training_hours,f.weeks.filter(n=>n>=84).length,
    l?p.names[l.source]:"—",l?(l.reasons.join(", ")||"Kept"):f.status])));
 const a=p.folds.filter(f=>f.status==="screened"), w=a.flatMap(f=>f.weeks);
 el("attrition").textContent=p.folds.length+" candidate periods · "+p.folds.filter(f=>f.status==="sparse training").length+
  " sparse training · "+(p.folds.length-a.length-p.folds.filter(f=>f.status==="sparse training").length)+
  " waiting for two previous lists · "+w.filter(n=>n>=84).length+" / "+w.length+" screened weeks with at least 84 hours.";
 el("hash").textContent="TKX-Lab "+p.version+" · SHA-256 "+p.sha256;
 compare(p);
}
el("panel").innerHTML=panels.map((p,i)=>'<option value="'+i+'">'+safe(p.title)+'</option>').join('');
el("panel").value="0";el("panel").onchange=draw;
el("price").oninput=el("target").onchange=()=>compare(panels[+el("panel").value]);
el("reset").onclick=()=>{el("price").value="25";el("target").value="rank";draw()};draw();
</script></html>"""
