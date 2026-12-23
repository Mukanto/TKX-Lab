"""K16 archive readers. Check the exact public snapshots before decoding."""
import io
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

from engine import digest

PANELS = {
    "au": ("Australian demand", "b1439c28a631766bd05ee327f1f430a887b9f53b38a8cd5c0769ded1fd4aaf5a"),
    "mel": ("Melbourne pedestrians", "6e81cb8cad43650e7e0f754a1103fc75c960e03387bae9b91146aa3241c9aa50"),
    "bj": ("Beijing PM2.5", "b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4"),
}


def monash(archive, electricity):
    member = next(n for n in archive.namelist() if n.endswith(".tsf"))
    lines = archive.read(member).decode("cp1252").split("@data")[1].strip().splitlines()
    columns = {}
    for line in lines:
        *labels, start, raw = line.split(":")
        stamp = pd.to_datetime(start, format="%Y-%m-%d %H-%M-%S").floor("h")
        values = np.array(raw.replace("?", "nan").split(","), dtype=float)
        if electricity:
            values = values[:2*(len(values)//2)].reshape(-1, 2).mean(axis=1)
        columns[labels[-1]] = pd.Series(values, index=pd.date_range(stamp, periods=len(values), freq="h"))
    if electricity:
        return pd.concat(columns, axis=1, join="inner")
    clock = pd.date_range("2015-01-01", "2020-01-01", inclusive="left", freq="h")
    panel = pd.DataFrame(columns, index=clock)
    return panel.loc[:, panel.loc["2015-01"].notna().mean() >= .90]


def beijing(archive):
    nested = next(n for n in archive.namelist() if n.endswith(".zip"))
    columns = {}
    with ZipFile(io.BytesIO(archive.read(nested))) as files:
        for name in files.namelist():
            if name.endswith(".csv"):
                f = pd.read_csv(io.BytesIO(files.read(name)))
                stamp = pd.to_datetime(f[["year", "month", "day", "hour"]])
                columns[f.station.iloc[0]] = pd.Series(f["PM2.5"].to_numpy(), index=stamp)
    clock = pd.date_range("2013-03-01", "2017-03-01", inclusive="left", freq="h")
    return pd.DataFrame(columns, index=clock).sort_index(axis=1)


def read_archive(path):
    checksum = digest(path)
    match = next((k for k, (_, h) in PANELS.items() if h == checksum), None)
    if not match:
        raise ValueError(f"Unrecognized K16 archive {Path(path).name}. See docs/weekly-results.md.")
    with ZipFile(path) as archive:
        panel = beijing(archive) if match == "bj" else monash(archive, match == "au")
    return PANELS[match][0], panel.index.to_numpy(dtype="datetime64[s]"), list(panel), panel.to_numpy(dtype=float)
