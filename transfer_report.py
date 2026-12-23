"""Self-contained report; local HTML, no remote fonts, scripts or data calls."""
from collections import Counter
from html import escape


def num(v):
    return f"{v:,.3f}"


def table(head, rows):
    header = "".join(f"<th>{s}</th>" for s in head)
    body = "".join("<tr>"+"".join(f"<td>{s}</td>" for s in row)+"</tr>" for row in rows)
    return f"<div class='scroll'><table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>"


def report(data):
    names = [escape(s) for s in data["names"]]
    def channels(ids):
        return ", ".join(names[i] for i in ids) or "—"
    def delta(x):
        ci = x["ci"]
        return (num(x["delta"]) + f" [{num(ci[0])}, {num(ci[1])}]" if ci else "One period")
    groups = data["results"]
    main = groups["12-1"]
    info = main["summary"]
    n = info["n"]
    top, freq = Counter(row["chosen"][0] for row in main["rows"]).most_common(1)[0]
    same = sum(r["chosen"]==r["volume"] for r in main["rows"])
    summary = []
    details = []
    for key, group in groups.items():
        delay, size = key.split("-")
        label = delay + " h · " + ("Largest excluded" if size=="ex" else size+" channel(s)")
        s = group["summary"]
        vol = s["comparisons"]["by_volume"]
        rnd = s["comparisons"]["random"]
        summary.append([f'<a href="#d{key}">{label}</a>',f'{s["hits"]}/{s["slots"]}',
            num(s["mean"]),num(vol["mean"]),num(rnd["mean"]),delta(vol),
            "Met" if s["supported"] else "Missed"])
        rows = []
        for row in group["rows"]:
            rows.append([row["train"]+" – "+row["train_end"], row["start"]+" – "+row["end"],
                         channels(row["chosen"]),channels(row["volume"]), channels(row["oracle"]),
                         num(row["gain"]), num(row["gain"]-row["by_volume"])])
        detail = table(["Training","Test","Historical choice","Volume rule","Best in hindsight",
                        "Gain","vs volume"],rows)
        details.append(f"""<section id="d{key}"><h2>{label}</h2>
        <p>{s['positive']}/{n} positive periods. Difference vs random with interval {delta(rnd)}.</p>
        {detail}<a href="#summary">Back to summary ↑</a></section>""")
    restore = []
    for lag in (12,24,48):
        s = groups[f"{lag}-1"]["summary"]
        restore.append([f"{lag} hours",s["old_sets"],s["eligible"],s["restored"] if s["eligible"] else "Unknown"])
    primary = table(["Delay and budget","Hits","Gain","Volume","Random","vs volume [95%]","Rule"],summary)
    repaired = table(["Delay","Past sets","Same flip direction","Preference restored"],restore)
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>TKX • Forward evaluation</title>
    <style>
    *{{box-sizing:border-box}}body{{margin:0;background:#f3f5f2;color:#133435;font:15px/1.55 'Segoe UI',sans-serif}}
    header{{background:#0e3435;color:white;padding:26px 4%}}h1{{font-size:clamp(24px,4vw,37px);letter-spacing:-1px}}
    main,.inner{{max-width:1190px;margin:auto}}main{{padding:18px}}h1,h2,p{{margin:6px 0 12px}}h2{{font-size:20px}}
    section{{margin:0 0 17px;border:1px solid #dbe5df;border-radius:14px;background:white;padding:22px;scroll-margin:12px}}
    .lead{{background:#dcf0e9}}.stats{{display:flex;flex-wrap:wrap;gap:16px 45px}}strong{{display:block;font-size:26px}}
    .scroll{{overflow:auto;margin:14px 0}}table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:14px}}
    td,th{{text-align:right;white-space:nowrap;border-bottom:1px solid #dee9e4;padding:10px}}th{{background:#edf4f0}}
    tr:hover{{background:#edf7f1}}td:first-child,th:first-child{{text-align:left}}a{{color:#006659}}small{{overflow-wrap:anywhere}}
    @media print{{section{{break-inside:avoid}}td,th{{white-space:normal;font-size:9px;padding:2px}}}}
    </style><header><div class="inner">TKX / LAB &nbsp; · &nbsp; {escape(data['file'])}
    <h1>Do critical channels retain their value?</h1>
    {data['channels']} channels · {n} test periods · {data['days']} training days and
    {data['days']} test days · {data['gap']}-day gap</div></header>
    <main><section class="lead"><h2>12-hour delay · One channel</h2>
    <div class="stats"><div>Most frequent<strong>{names[top]} · {freq}/{n}</strong></div>
    <div>Hits<strong>{info['hits']}/{n}</strong></div>
    <div>Same as volume<strong>{same}/{n}</strong></div>
    <div>Mean savings<strong>{num(info['mean'])}</strong></div></div>
    <p>{'The volume rule chose the same channel every time. No added benefit.' if same==n else
    'Both comparisons cleared the threshold.' if info['supported'] else 'No clear advantage against both controls.'}</p>
    <b>Simulated delays.</b> This historical replay cannot guarantee future performance.</section>
    <section id="summary"><h2>Selection methods</h2>
    <p>Gain measures the drop in the daily method’s fleet-wide MAE when selected channels arrive on time.
    Higher is better. Volume selects channels with the largest historical mean absolute levels.</p>
    {primary}
    <p>Hits count channels also ranked highest by later savings. Ties follow column order.
    Exclusion removes the largest candidate and keeps all targets.</p>
    <p>The rule requires positive savings in at least 70% of periods and positive lower bounds
    on both paired 95% intervals. The 10,000 bootstrap draws are descriptive given few periods
    and reused history. No adjustment for multiple comparisons.</p></section>
    <section><h2>Can a past list restore the original preference?</h2>
    <p>For each historical reversal between daily and weekly, freeze the smallest set restoring the original preference.
    Reapply it when the same reversal recurs. This comparison has no fixed budget.</p>
    {repaired}</section><h2>Period details</h2>{''.join(details)}
    <small>TKX-Lab {data['version']} · SHA-256 {data['sha256']}</small></main></html>"""
