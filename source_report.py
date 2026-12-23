"""Offline summary of direct savings and directional matches."""
from collections import Counter, defaultdict
from html import escape
from statistics import mean

from transfer_report import table


def source_report(data):
    names = [escape(s) for s in data["names"]]
    folds = data["folds"]
    n = len(folds)
    k = data["budget"]

    def num(value):
        return f"{value:+.5f}"

    def summary(key, label):
        rule = data[key]
        result = "Met" if rule["passed"] else "Insufficient folds" if n < 10 else "Missed"
        return [label, num(rule["mean"]), f'{rule["positive"]}/{n}', num(rule["floor"]), result]

    tests = table(["Comparison", "Mean margin", "Wins", "Floor", "Rule"], [
        summary("direct", "Direct vs stronger control"),
        summary("peer", "Links from shortlist"),
        summary("pool", "Links from any source · exploratory")])
    direct = table(["Selection", "Mean score", "Fleet MAE saved"], [
        [label, num(data["means"][key]),
         num(mean(f["direct"]["fleet_mae_savings"][key] for f in folds))
         if key in ("selected", "raw", "volume") else "—"]
        for key, label in (("selected", "Scale-free"), ("raw", "Raw savings"),
                           ("volume", "Mean absolute level"), ("random", "Expected uniform draw"),
                           ("oracle", "Best in hindsight"))])
    counts = Counter(i for f in folds for i in f["selection"]["selected"])
    selected = []
    for i, count in counts.most_common():
        scores = [f["direct"]["test_scores"][i] for f in folds if i in f["selection"]["selected"]]
        selected.append([names[i], f"{count}/{n}", sum(v > 0 for v in scores), num(mean(scores))])
    history = table(["Source", "Times selected", "Positive tests", "Mean when selected"], selected)
    periods = table(["Test start", "Selected on past data", "Direct margin", "Hits", "Shortlist", "Any"], [
        [f["start"], ", ".join(names[i] for i in f["selection"]["selected"]),
         num(f["direct"]["contrast"]), f'{f["direct"]["hits"]}/{k}',
         num(f["peer"]["contrast"]), num(f["pool"]["contrast"])] for f in folds])

    switches = data["switching"]
    first = ", ".join(names[i] for i in switches["initial"])
    if switches["rows"]:
        ceiling = num(switches["break_even"]) if switches["activations"] else "undefined"
        stability = f"""<p>Keep the first list ({first}) as a control. Across later periods the rolling
        list won {switches['wins']}, tied {switches['ties']} and lost {switches['losses']}.
        Mean score difference {num(switches['mean'])}. New activations {switches['activations']}.</p>
        <p>Break-even penalty per activation in summed score units {ceiling}. A negative value means
        the rolling list lost even before switching costs. This assumes equal slot value and excludes
        recurring fees. It cannot be converted to money without an explicit valuation.</p>"""
    else:
        stability = "<p>At least two periods are required.</p>"

    diagnostic = data["reliability"]
    def stats_row(label, group):
        n = group["count"]
        if not n:
            return [label, "—", "—", "—", "—"]
        return [label, f'{group["hits"]}/{n}', f'{group["positive"]}/{n}',
                num(group["mean"]), num(group["worst"])]

    headers = ["Selection", "Later top list", "Positive score", "Mean R", "Worst R"]
    stability_groups = table(headers, [
        stats_row(key.replace("_", " ").capitalize(), stats)
        for key, stats in diagnostic["groups"].items()])
    weekly = table(["Weekly slots", "Top list", "Positive", "Negative", "Zero", "Worst R"], [
        [key.capitalize(), f'{g["hits"]}/{g["count"]}', g["positive"], g["negative"],
         g["count"]-g["positive"]-g["negative"], num(g["worst"])]
        for key, g in diagnostic["weeks"].items() if g["count"]])
    individual = table(["Source", *headers[1:]], [
        stats_row(names[int(i)], stats) for i, stats in diagnostic["sources"].items()])
    comparisons = []
    details = []
    for key, label in (("peer", "Shortlist"), ("pool", "Any source · exploratory")):
        blocks = [f[key] for f in folds]
        comparisons.append([label, f'{mean(b["distinct_sources"] for b in blocks):.1f}',
                            num(mean(b["incremental"] for b in blocks)),
                            num(mean(b["versus_own"] for b in blocks))])
        links = defaultdict(list)
        for b in blocks:
            for e in b["edges"]:
                links[e["source"], e["target"]].append(e)
        rows = []
        for (src, target), edges in sorted(links.items(), key=lambda pair: (-len(pair[1]), pair[0]))[:40]:
            rows.append([names[src], names[target], len(edges),
                         sum(min(e["incremental"], e["versus_own"]) > 0 for e in edges),
                         *[num(mean(e[field] for e in edges))
                           for field in ("train_corr", "incremental", "versus_own")]])
        pairs = table(["Source", "Target", "Matches", "Beat both", "Train r", "vs delayed", "vs own"], rows)
        details.append(f"<details><summary>{label} · {len(links)} distinct pairs</summary>{pairs}</details>")
    peer = table(["Candidate set", "Sources used per fold", "vs delayed", "vs own history"], comparisons)
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>TKX · Source evaluation</title>
<style>
body{{margin:0;background:#f3f5f2;color:#123638;font:16px/1.55 'Segoe UI',sans-serif}}
main,header div{{max-width:1040px;margin:auto}}header{{background:#103738;color:white;padding:32px 5%}}
main{{padding:20px}}h1,h2,p{{margin:6px 0 12px}}h1{{font-size:clamp(24px,4vw,38px)}}h2{{font-size:22px}}
section{{background:white;border:1px solid #d6e4de;border-radius:14px;margin-bottom:18px;padding:22px}}
section:first-child{{background:#e1f3eb}}p{{max-width:85ch}}.scroll{{overflow:auto;margin:15px 0}}
table{{width:100%;border-collapse:collapse;background:white;font-size:14px;font-variant-numeric:tabular-nums}}
td,th{{text-align:right;padding:10px;white-space:nowrap;border-bottom:1px solid #dde7e3}}
th{{background:#164944;color:white}}td:first-child,th:first-child{{text-align:left}}
tr:hover{{background:#eff8f4}}summary{{cursor:pointer;font-weight:600;padding:8px 0;color:#006454}}
small,header{{overflow-wrap:anywhere}}</style>
<header><div>TKX / LAB &nbsp; · &nbsp; {escape(data['file'])}
<h1>Which sources benefit from timely readings?</h1>
{len(names)} channels · {k} selected · {n} test periods · {data['days']} days per window · 4-day gap</div></header>
<main><section><h2>Historical replay with a simulated 24-hour delay</h2>
{tests}<p>Each rule requires at least ten periods, a positive margin in 90% or more and an average
at least as large as the floor. The direct rule also requires positive average value.
These are engineering checks. They establish neither statistical significance nor future reliability.</p></section>
<section><h2>Value for the source’s own forecast</h2>
<p>Compare yesterday’s reading with the reading two days ago. The score is the drop in mean
absolute error (MAE) divided by the sum of both errors. A double zero scores zero.
Positive is better. Scores are unitless and are not percentage reductions.</p>
{direct}<p>The direct margin compares the scale-free list with the better of the two historical controls
in each test period. Fleet savings divide total raw error savings by all channels. Only interpret
that column when units are comparable.</p>
<details open><summary>{data['hits']} of {n*k} selected slots also ranked in the later top {k}</summary>
{history}</details></section>
<section><h2>Is it worth changing the list? · Exploratory</h2>{stability}</section>
<section><h2>Do repeat picks stay critical?</h2>
<p>From period three onward, a recurring source also appeared on the two preceding training lists.
Stress means the daily forecast error grew by more than 25% from training to test.
This label is available only in hindsight. Normal covers remaining slots.</p>
{stability_groups}
<p>A hit means later top-list membership. A positive score means a gain even if another source
did better. Empty groups have no estimate. Slots can share a period or source.</p>
<details><summary>All selected sources from period three onward</summary>{individual}</details>
<h2>Short failures inside a long test</h2>
<p>{diagnostic['with_reversals']} of {diagnostic['positive_slots']} positive source-periods with
weekly data had a negative week. Weeks start at the test boundary. Partial weeks are omitted.
The same stress threshold applies to weekly error relative to training.</p>{weekly}</section>
<section><h2>Does a timely source help other targets?</h2>
<p>Each remaining target uses one source chosen on training residuals. Compare the model with a timely
source against both a model with delayed source data and one using only target history and calendar.
The smaller of the two mean scores in each period is the margin.</p>{peer}
<p>Searching all other channels relaxes the budget. Repeated matches can arise from shared patterns.
They do not establish causation. Tables show up to 40 pairs by match count, ties by column order.
Values average over matches only. The JSON includes every match.</p>{''.join(details)}</section>
<section><h2>Test periods</h2>{periods}</section>
<small>TKX-Lab {data['version']} · SHA-256 {data['sha256']}</small></main></html>"""
