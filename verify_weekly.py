"""Cross-check the weekly engine using calendar slicing and column-wise pandas losses."""
from argparse import ArgumentParser
from pathlib import Path
import json

import pandas as pd

from weekly import run, snapshot
from verify_study import compare
from weekly_data import read_archive


def check(value, message):
    if not value:
        raise ValueError(message)


def cross_check(result, panel):
    k = result["budget"]
    frame = pd.DataFrame(panel[2], index=pd.DatetimeIndex(panel[0]))
    end = (frame.index[-1] + pd.Timedelta(hours=1)).floor("D")
    late = (frame - frame.shift(48)).abs()
    early = (frame - frame.shift(24)).abs()
    common = (late.notna() & early.notna()).all(axis=1)
    late, early = late[common], early[common]

    def rank(start, days):
        finish = start + pd.Timedelta(days=days)
        mask = (late.index >= start) & (late.index < finish)
        a, b = late.loc[mask].mean(), early.loc[mask].mean()
        r = ((a-b)/(a+b)).fillna(0.)
        return int(mask.sum()), r.round(12).nlargest(k, keep="first").index.tolist(), r

    dates = []
    while end - frame.index[0] >= pd.Timedelta(days=212):
        dates.append(end - pd.Timedelta(days=90))
        end -= pd.Timedelta(days=90)
    check(len(dates) == len(result["folds"]), "Calendar mismatch")
    past = []
    expected = {}
    for start, fold in zip(reversed(dates), result["folds"]):
        label = start.strftime("%Y-%m-%d")
        check(label == fold["start"], "Start date mismatch")
        left = start - pd.Timedelta(days=94)
        n, chosen, score = rank(left, 90)
        check(n == fold["training_hours"], "Training coverage mismatch")
        if n < 1080:
            past.clear()
            check(fold["status"] == "sparse training", "Unexpected sparse selection")
            continue
        check(chosen == fold["selected"], "Ranking mismatch")
        if len(past) >= 2:
            halves = [rank(left+pd.Timedelta(days=i), 45) for i in (0, 45)]
            for j in range(12):
                count, winners, scores = rank(start+pd.Timedelta(days=7*j), 7)
                check(count == fold["weeks"][j], "Weekly coverage mismatch")
                if count < 84:
                    continue
                for i in chosen:
                    again = i in past[-1] and i in past[-2]
                    accepted = again and score[i] > 0 and all(
                        h >= 540 and i in ids and r[i] > 0 for h, ids, r in halves)
                    expected[label, j+1, i] = (again, bool(accepted), i in winners, scores[i])
        past.append(chosen)
    for row in result["rows"]:
        key = row["start"], row["week"], row["source"]
        again, accepted, hit, score = expected.pop(key)
        check((again, accepted, hit) == (row["recurring"], row["accepted"], row["hit"]),
              f"Classification mismatch at {key}")
        check(abs(score-row["score"]) < 1e-10, f"Score mismatch at {key}")
    check(not expected, "Omitted eligible decisions")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", type=Path)
    args = parser.parse_args()
    reference = Path(__file__).with_name("docs") / "weekly-reference.json"
    refs = json.loads(reference.read_text(encoding="utf-8"))
    for path in args.archives:
        result = run(path)
        cross_check(result, read_archive(path)[1:])
        compare(refs[result["sha256"]], snapshot(result))
        print(result["title"], len(result["rows"]), "source-weeks verified")


if __name__ == "__main__":
    main()
