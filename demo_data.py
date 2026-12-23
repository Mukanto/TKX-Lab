"""Reproducible example for an installation without the private project data."""
from pathlib import Path
import json
import numpy as np
import pandas as pd


def example(folder):
    path = Path(folder) / "Synthetic.csv"
    n = 1096*24
    rng = np.random.default_rng(42)
    t = np.arange(n)
    frame = pd.DataFrame({"date": pd.date_range("2020-01-01", periods=n, freq="h")})
    for i in range(12):
        shift = np.where(t < n//2, i==0, i==1)
        wave = 10*np.sin(t*(2*np.pi/24)) + 6*np.cos(t*(2*np.pi/168))
        level = np.cumsum(rng.normal(0, 0.6, n))
        frame[f"S{i+1:02d}"] = np.round((100 + wave + level) * (1 + 5*shift), 3)
    frame.iloc[3000:3012, 1:] = frame.iloc[3000, 1:].to_numpy()
    frame.to_csv(path, index=False, lineterminator="\n")
    return path


def receipts(path):
    """Synthetic service with batches of two, then four slots per update."""
    base = 1735689600
    with Path(path).open("w", encoding="utf-8", newline="\n") as f:
        for i in range(48):
            tick = base + 15*i
            batch = 2 if i < 24 else 4
            row = dict(scheduled=tick, sent=tick+.1, received=tick+.5,
                       measured=tick-15*(i%batch)-5, status="200", bytes=512)
            print(json.dumps(row), file=f)


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent / "reports"
    folder.mkdir(exist_ok=True)
    receipts(folder / "synthetic-requests.jsonl")
