"""Offline access-policy explorer. Choose on earlier data, evaluate on later data."""
from html import escape
import json

from transfer_report import table


def report(result):
    receipts = result["mode"] == "receipts"
    unit = "age in seconds" if receipts else "mean absolute error"
    title = "How fresh is the latest response?" if receipts else "How often should the feed refresh?"
    if receipts:
        details = f"""{result['slots']} scheduled slots · {result['completed']} valid responses ·
        {result['distinct']} distinct measurement times · {result['start']}"""
        caveat = f"""The dense schedule was observed. Slower plans reuse subsets of those responses,
        assuming unchanged delivery times. Only completed responses enter a decision.
        Median successful request time {result['median_seconds']:.3f} seconds.
        Excluded deadlines {result['excluded']}. Freshness alone cannot establish forecast accuracy."""
        diagnostics = table(["Interval", "Later calls", "Body bytes", "Worst age (s)", "Decisions"], [
            [name, v["calls"], f'{v["bytes"]:,}', f'{v["worst"]:.2f}', v["decisions"]]
            for name, v in result["test"].items()])
        diagnostics = f"<section><h2>Second half of the log</h2>{diagnostics}</section>"
        if result["phase_test"]:
            phase = result["phase_test"]
            bounds = table(["Interval", "Min age (s)", "Max age (s)", "Worst loss", "Offsets beating densest"], [
                [k, f'{min(v["error"] for v in variants):.2f}', f'{max(v["error"] for v in variants):.2f}',
                 f'<span id="worst{i}"></span>', f'<span id="wins{i}"></span>']
                for i, (k, variants) in enumerate(phase["plans"].items())])
            diagnostics += f"""<section><h2>Does starting a little later matter?</h2>
            <p>All start offsets on the recorded grid, compared on {phase['decisions']} paired deadlines
            in the second half after eight warm-up slots. Ages are means across deadlines.
            Strict wins compare age plus the current penalty against the densest plan.
            This exploratory check leaves the original selection unchanged.</p>{bounds}</section>"""
    else:
        test = result["evaluation"]
        names = ", ".join(escape(s) for s in test["names"])
        daily = ", ".join(escape(s) for s in result["daily_sources"]) or "none"
        details = f"""{result['selection']['year']} selection · {test['year']} evaluation ·
        February to November · {names}"""
        caveat = f"""One shared request starts a minute before each scheduled hour with one second
        of transport. Persist the newest value for next-hour forecasts. Sources using a matching
        hour of day instead are {daily}. Input timestamps govern visibility. Historical publication
        stamps can precede client availability. Schedules are simulated."""
        months = table(["Month", "Usable hours", "Coverage", "Selected MAE", "Best interval in hindsight"], [
            [f'{test["year"]}-{m["month"]:02d}', f'{m["observed"]}/{m["scheduled"]}',
             f'{100*m["observed"]/m["scheduled"]:.1f}%' + (" · sparse" if m["observed"] < .9*m["scheduled"] else ""),
             f'<span id="mae{i}"></span>', f'<span id="best{i}"></span>']
            for i, m in enumerate(test["months"])])
        diagnostics = f"""<section><h2>When conditions change</h2><p id="monthly"></p>{months}
        <p>Months below 90% coverage are flagged. All plans use the same targets.
        Missing measurements may still bias results. No backfilling from the future.</p>
        <p id="delay"></p></section>"""
    def ranges(which):
        return table(["Best interval", "Penalty from", "Up to"], [
            [row["plan"], f'{row["minimum"]:,.3f}',
             "No limit" if row["maximum"] is None else f'{row["maximum"]:,.3f}']
            for row in result[which]])
    rows = table(["Poll", "Calls / decision", "Earlier", "Later", "Later incl. cost"], [
        [k, f'{result["test"][k]["rate"]:.4f}', f'{v["error"]:.3f}',
         f'{result["test"][k]["error"]:.3f}', f'<span id="total{i}"></span>']
        for i, (k, v) in enumerate(result["train"].items())])
    payload = json.dumps(result, allow_nan=False).replace("<", r"\u003c")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>TKX · Access planner</title><style>
body{{margin:0;background:#f3f6f4;color:#153a3b;font:16px/1.55 'Segoe UI',sans-serif}}
header{{background:#113c3d;color:white;padding:30px 5%}}main,header div{{max-width:990px;margin:auto}}
main{{padding:20px}}section{{background:white;border:1px solid #dae5dd;border-radius:14px;padding:22px;margin-bottom:16px}}
h1,h2,p{{margin:5px 0 12px}}h2{{font-size:21px}}h1{{font-size:clamp(24px,4vw,36px)}}
.flex{{display:flex;flex-wrap:wrap;gap:12px 36px;margin:15px 0}}.flex b{{display:block;font-size:26px}}
.scroll{{overflow:auto}}table{{width:100%;font-variant-numeric:tabular-nums;border-collapse:collapse;font-size:14px}}
td,th{{padding:10px;border-bottom:1px solid #dae5dd;text-align:right;white-space:nowrap}}
th{{background:#164849;color:white}}td:first-child,th:first-child{{text-align:left}}
section:first-child,tr:hover{{background:#e2f3eb}}input,button{{font:inherit;padding:7px;border:1px solid #8ab7aa;border-radius:6px}}
input{{width:9em}}button,summary{{cursor:pointer}}button{{background:white;color:#15423e}}small{{overflow-wrap:anywhere}}
</style><header><div>TKX / LAB &nbsp; · &nbsp; ACCESS PLANNER<h1>{title}</h1>{details}</div></header>
<main><section><label>Penalty per request <input type="number" min="0" max="1e100" step="any" id="price" value="{result['penalty']}"></label>
<button id="reset">Reset</button><div class="flex" aria-live="polite"><div>Earlier choice<b id="pick"></b></div>
<div>Later best<b id="best"></b></div><div>Excess cost per decision<b id="regret"></b></div></div>
<p>Minimize {unit} plus the penalty multiplied by calls per decision. The penalty is in equivalent
loss units. No currency rate is assumed. Price changes explore scenarios and cannot validate
a new decision on the same test data.</p></section>
<section><h2>Access plans</h2>{rows}<p>{caveat}</p></section>{diagnostics}
<section><h2>Where the preferred interval changes</h2>
<p>Costs above a boundary favor the less frequent plan. Ties favor fewer calls.
Bounds are rounded for display.</p><h3>Selection data</h3>{ranges("train_frontier")}
<details><summary>Later data · hindsight only</summary>{ranges("test_frontier")}</details></section>
<small>TKX-Lab {result["version"]} · The JSON records the original decision.</small></main>
<script type="application/json" id="data">{payload}</script>
<script>
const byId = id => document.getElementById(id), d = JSON.parse(byId('data').textContent);
function show() {{
  const price = byId('price').valueAsNumber;
  if (!Number.isFinite(price) || price < 0 || price > 1e100) return;
  const cost = v => v.error + price * v.rate;
  const pick = rows => Object.keys(rows).sort((a,b) =>
    cost(rows[a])-cost(rows[b]) || rows[a].rate-rows[b].rate)[0];
  const plan = pick(d.train), best = pick(d.test);
  byId('pick').textContent = plan;
  byId('best').textContent = best;
  byId('regret').textContent = (cost(d.test[plan])-cost(d.test[best])).toFixed(3);
  Object.values(d.test).forEach((v,i) => byId('total'+i).textContent=cost(v).toFixed(3));
  if (d.phase_test) {{
    const groups = Object.values(d.phase_test.plans);
    groups.forEach((vs,i) => {{
      byId('worst'+i).textContent=Math.max(...vs.map(cost)).toFixed(3);
      byId('wins'+i).textContent=vs.filter(v=>cost(v)<cost(groups[0][0])).length+' / '+vs.length;
    }});
  }}
  if (d.mode === 'forecast') {{
    let wins = 0;
    d.evaluation.months.forEach((m,i) => {{
      const k = pick(m.plans);
      wins += Number(plan === k);
      byId('mae'+i).textContent = m.plans[plan].error.toFixed(3);
      byId('best'+i).textContent = k;
    }});
    byId('monthly').textContent = 'The selected interval was best in '+wins+' of 10 later months.';
    byId('delay').textContent = 'With five extra minutes of visibility delay, later MAE for this interval changes from '+
      d.test[plan].error.toFixed(3)+' to '+d.evaluation.extra_delay[plan].error.toFixed(3)+'.';
  }}
}}
byId('price').oninput=show;
byId('reset').onclick=()=>{{byId('price').value=d.penalty;show()}};
show();
</script></html>"""
