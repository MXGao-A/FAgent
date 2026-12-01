"""Where the data live: one Parquet file per table, or per table and year for daily tables."""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd


def root() -> Path:
    p = Path(os.environ.get("FAGENT_DATA", "~/fagent_data")).expanduser()
    p.mkdir(parents=True, exist_ok=True)
    return p


def path(table: str, year: int | None = None) -> Path:
    d = root() / table
    d.mkdir(parents=True, exist_ok=True)
    return d / (f"{year}.parquet" if year is not None else "all.parquet")


def write(df: pd.DataFrame, table: str, year: int | None = None) -> Path:
    """Write atomically: to a temporary file first, then rename, so an interrupted run never leaves half a file."""
    p = path(table, year)
    tmp = p.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.replace(p)
    return p


def read(table: str, years: list[int] | None = None) -> pd.DataFrame:
    d = root() / table
    if years is None:
        files = sorted(d.glob("*.parquet"))
    else:
        files = [d / f"{y}.parquet" for y in years if (d / f"{y}.parquet").exists()]
    if not files:
        raise FileNotFoundError(f"no data for table {table!r} under {d}")
    return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)


def exists(table: str, year: int | None = None) -> bool:
    return path(table, year).exists()
