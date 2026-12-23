"""Offline TKX-Lab command line."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from html import escape
import json
from arrivals import audit_arrivals, arrival_report
from engine import run
from weekly import run as weekly_run
from weekly_report import weekly_report
from access import receipt_study, forecast_study
from access_report import report as access_report
from sources import run_sources
from source_report import source_report
from ledger import audit
from transfer import run_transfer
from transfer_report import report
from demo_data import example

ROOT = Path(__file__).resolve().parent


def evidence_html(result):
    def cell(v):
        return escape(str(v)) if v is not None else "—"
    rows = []
    for h in result["history"]:
        row = [h["time"], h["pending"], h["observed"]]
        row += [f"{m:.5g}" for m in h["mae"]] if h["mae"] else [None,None]
        row += [h["status"], h["preferred"], ", ".join(str(x["row"]) for x in h["events"])]
        rows.append("<tr>"+"".join("<td>"+cell(v)+"</td>" for v in row)+"</tr>")
    cols = ["Time (UTC)", "Pending", "Observed", *[s+" MAE" for s in result["models"]], "Status", "Lower MAE", "Outcome rows"]
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>TKX • Decision history</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>body{{margin:5% auto;width:90%;max-width:1150px;font:16px/1.55 Segoe UI,sans-serif;background:#f5f6f2;color:#153739}}
    table{{border-collapse:collapse;width:100%;background:white}}th,td{{text-align:left;padding:12px;border-bottom:1px solid #dae2dc}}
    th{{background:#123e3c;color:white}}div{{overflow:auto}}p{{max-width:83ch}}b{{color:#006758}}</style>
    <b>TKX / LAB &nbsp; · &nbsp; EXTERNAL FORECASTS</b><h1>Decision history</h1>
    <p>{result["total"]} matched forecast pairs. The history starts when the last forecast is issued. Each new observation or revision updates the result. Errors are provisional while outcomes are pending. Timing violations or unknown input times block the comparison.</p>
    <div><table><tr>{''.join('<th>'+cell(k)+'</th>' for k in cols)}</tr>{''.join(rows)}</table></div>
    <p><b>Violations</b> {cell(result['violations'])} · <b>Rows with unknown input times</b> {cell(result['unknown'])}</p>
    <p>The audit uses declared input times and cannot inspect training data. Events arriving together are applied together. The history is reconstructed from the supplied files.</p></html>"""


def main():
    p = ArgumentParser(description="Offline forecast audit")
    p.add_argument("--data", type=Path, help="Hourly measurement CSV")
    p.add_argument("--delay", type=Path, help="Matching CSV of delays in hours")
    p.add_argument("--days", type=int, default=90)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--weekly", nargs="*", type=Path, metavar="PANEL",
                      help="Weekly reliability and abstention audit for CSVs or K16 archives")
    mode.add_argument("--transfer", action="store_true", help="Evaluate raw savings in later periods")
    mode.add_argument("--sources", action="store_true", help="Evaluate scale-free rankings and predictive links")
    mode.add_argument("--arrivals", type=Path, help="First-release replay of an hourly arrival CSV")
    mode.add_argument("--receipts", type=Path, help="Replay a JSONL log of actual requests")
    mode.add_argument("--optimize", nargs=2, type=Path, metavar=("PRIOR", "LATER"),
                      help="Compare polling schedules on two hourly feed logs")
    p.add_argument("--years", type=int, nargs=2, help="Selection and test years (default 2025 2026)")
    p.add_argument("--daily-source", action="append", help="Use a matching hour of day for this source")
    p.add_argument("--penalty", type=float, help="Penalty per request in equivalent loss units")
    p.add_argument("--request-cost", type=float, help="Price per shared feed request, in your units")
    p.add_argument("--transport-seconds", type=int, help="Simulated poll response time (0–299)")
    p.add_argument("--advance-seconds", type=int, help="Start each poll this many seconds early (0–299)")
    p.add_argument("--synthetic", action="store_true", help="Generate a reproducible panel")
    p.add_argument("--forecasts", type=Path)
    p.add_argument("--outcomes", type=Path)
    p.add_argument("--output", type=Path, default=ROOT / "reports")
    args = p.parse_args()
    if args.weekly is not None:
        if any((args.data, args.delay, args.forecasts, args.outcomes)) or args.days != 90:
            p.error("--weekly uses fixed 90-day windows and takes its own panel paths.")
        if bool(args.weekly) == args.synthetic:
            p.error("Use --weekly with one or more panel paths, or --weekly --synthetic.")
    if (args.receipts or args.optimize) and any((args.data, args.delay, args.synthetic, args.forecasts, args.outcomes)):
        p.error("Access planning takes separate logs.")
    if (args.years or args.daily_source) and not args.optimize:
        p.error("--years and --daily-source require --optimize.")
    if args.penalty is not None and not (args.receipts or args.optimize):
        p.error("--penalty requires --optimize or --receipts.")
    if args.arrivals and any((args.data, args.delay, args.synthetic, args.forecasts, args.outcomes)):
        p.error("--arrivals takes one log, separately from other inputs.")
    if not args.arrivals and any(v is not None for v in (
            args.request_cost, args.transport_seconds, args.advance_seconds)):
        p.error("Polling options require --arrivals.")
    if bool(args.forecasts) != bool(args.outcomes) or (args.forecasts and (args.data or args.delay)):
        p.error("--forecasts and --outcomes must be provided together without measurements.")
    if args.delay and not args.data:
        p.error("--delay requires --data.")
    if (args.transfer or args.sources) and (args.forecasts or args.delay):
        p.error("--transfer and --sources use only simulated delays and measurement data.")
    if args.synthetic and (args.data or args.forecasts):
        p.error("--synthetic requires no external input files.")
    try:
        out = args.output
        out.mkdir(exist_ok=True, parents=True)
        if args.weekly is not None:
            if args.synthetic:
                with TemporaryDirectory() as folder:
                    data = [weekly_run(example(folder))]
            else:
                data = [weekly_run(path) for path in args.weekly]
            html = weekly_report(data)
            stem = "Weekly"
        elif args.receipts:
            data = receipt_study(args.receipts, 30 if args.penalty is None else args.penalty)
            html = access_report(data)
            stem = "Receipts"
        elif args.optimize:
            data = forecast_study(*args.optimize, *(args.years or (2025, 2026)),
                                  daily_sources=args.daily_source or (),
                                  penalty=100 if args.penalty is None else args.penalty)
            html = access_report(data)
            stem = "Access"
        elif args.arrivals:
            data = audit_arrivals(args.arrivals, args.days, args.request_cost,
                                  args.transport_seconds or 0, args.advance_seconds or 0)
            html = arrival_report(data)
            stem = "Arrivals"
        elif args.forecasts:
            data = audit(args.forecasts, args.outcomes)
            html = evidence_html(data)
            stem = "Decision"
        else:
            with TemporaryDirectory() as folder:
                paths = [args.data] if args.data else [ROOT.parent/"psc"/"data"/f"{n}.csv" for n in ("ECL","ETTh2")]
                if args.transfer or args.sources:
                    paths = paths[:1]
                if args.synthetic or (not args.data and not all(x.is_file() for x in paths)):
                    paths = [example(folder)]
                    print("Using synthetic data.")
                if args.sources:
                    data = run_sources(paths[0], args.days)
                    html = source_report(data)
                    stem = "Sources"
                elif args.transfer:
                    data = run_transfer(paths[0], args.days)
                    html = report(data)
                    stem = "Transfer"
                else:
                    data = [run(path, args.days, args.delay) for path in paths]
                    payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
                    html = (ROOT/"report.html").read_text(encoding="utf-8").replace("__RESULTS__", payload)
                    stem = "Audit" if not args.data else "Custom"
        for suffix, content in ((".html", html), (".json", json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2))):
            dest = out / (stem + suffix)
            inputs = [args.data, args.delay, args.forecasts, args.outcomes, args.arrivals,
                      args.receipts, *(args.optimize or []), *(args.weekly or [])]
            if dest.resolve() in {i.resolve() for i in inputs if i}:
                p.error("Input and output must differ.")
            dest.write_text(content, encoding="utf-8")
            print(dest)
    except (ValueError, OSError, OverflowError) as problem:
        p.error(str(problem))


if __name__ == "__main__":
    main()
