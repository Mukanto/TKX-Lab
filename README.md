# TKX-Lab 0.3.0

Which data feeds are worth getting sooner? TKX-Lab replays hourly forecasts with delayed readings, ranks channels using past data and tests those choices on later periods. Reports run locally and include the underlying numbers in JSON.

[Study results](docs/findings.md) · [Source evaluation design](docs/K04-K05-design.md) · [Exploratory follow-up](docs/K06-design.md) · [Optional Truth_Gate checks](docs/truth-gate.md)

## Quick start

Use Python 3.11 or later in a virtual environment.

```sh
git clone https://github.com/Mukanto/TKX-Lab.git
cd TKX-Lab
python -m pip install -r requirements.txt
python tkx.py --synthetic --sources
```

Open `reports/Sources.html`. Expand the source pairs to see which relationships recur and how often a timely reading beats both controls. The synthetic example demonstrates the workflow. Published results use separate historical datasets.

On Windows, **Start.cmd** opens the Tk desktop launcher. Each desktop run gets a timestamped folder. The CLI replaces reports for the same mode and destination. Choose a different directory with `--output` to keep runs separate. Version 0.3 changes the command names, launcher, output names and some JSON fields to English. Update scripts written for 0.2 before upgrading.

## Choose the question

| Command after `python tkx.py` | Report | Question |
|---|---|---|
| `--data panel.csv --sources` | Sources | Where does timely access improve a channel's own forecast relative to its errors? Can the same reading help other targets? |
| `--data panel.csv --transfer` | Transfer | Which sources save the most raw MAE across all channels under 12, 24 and 48 hours of delay? |
| `--data panel.csv --days 30` | Custom | Does simulated delay reverse the preferred method? Which smallest set restores it? |
| `--data panel.csv --delay delays.csv` | Custom | How do the four built-in methods perform under supplied arrival delays? |
| `--forecasts examples/forecasts.csv --outcomes examples/outcomes.csv` | Decision | How would late observations and corrections change the ranking of two external models? |

Use `--synthetic` in place of `--data panel.csv` for built-in simulations. The basic demo writes `Audit.html`. Without an explicit dataset the basic audit looks for both ECL.csv and ETTh2.csv in `../psc/data/`. The two historical selection modes look for ECL.csv there. Missing defaults trigger a labeled synthetic example.

**Separate the objectives.** On ECL, ranking by relative improvement beat both simple controls in all ten historical test periods on that metric. Ranking by raw savings saved substantially more total error. Neither tested cross-channel policy reliably beat both of its controls. All delays were simulated. No field intervention follows from these observations.

### Hourly CSV

Supply consecutive full hours in ascending order, UTF-8, comma-separated, unique column names, finite numeric values and no gaps. Timestamps without offsets are interpreted as UTC. Use the end of the measurement interval if a row aggregates an hour. The timestamp should represent when the value first exists.

```csv
date,S1,S2
2026-01-01T00:00:00Z,8.1,21
2026-01-01T01:00:00Z,8.4,19
```

The audit needs 28 days of history before the requested complete days. It drops an incomplete final UTC day. An optional delay CSV must match the same dates and columns. Provide nonnegative hours in each cell, including fractions such as `0.5`. The minimum repair set assumes independent forecasts and equal cost per channel.

Both historical selection modes need two windows of `--days` days each, four days between them and 28 days of history. At the default 90 days that means at least 212 days for one fold. The test windows are disjoint. A previous test may later become history. The source study needs at least two channels and uses one expedited channel below ten channels, five otherwise. The published rules use 90-day windows. Changing the duration creates a separate experiment.

### External models

Match the [forecast](examples/forecasts.csv) and [outcome](examples/outcomes.csv) schemas. Use explicit UTC offsets or Z. Supply both models for each series, issue time and target. A forecast must precede its target. The declared latest input availability must be known and no later than issue. The audit cannot inspect training data or infer forecasts under alternative delays.

Keep each revision as a new outcome row with its actual arrival time. The audit reconstructs the history, groups simultaneous events and waits for complete coverage before choosing by MAE. Reports can contain channel names, errors and observed values. Review them before sharing.

## Verification

```sh
python -m unittest
python tkx.py --synthetic
node test_report.cjs
```

Node.js runs offline logic checks for the interactive audit. GitHub Actions also exercises all report modes. For byte-identical historical inputs, run `python verify_study.py ECL.csv ETTh2.csv` to recompute the [published summaries](docs/reference.json). Data files are excluded. See [reproduction notes](docs/findings.md#reproduction).

## Contributors

- [Mukanto](https://github.com/Mukanto) — project owner, research direction and original work.
- OpenAI Codex — AI-assisted experiment design, implementation, testing and documentation.
