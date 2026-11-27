"""Market data: a panel of daily fields (date x stock) plus point-in-time index membership.

The real data is the public Qlib China A-share daily dataset - the same archive RD-Agent downloads with
``python -m qlib.run.get_data qlib_data --region cn``. Only the files are used; Qlib itself is not needed.
The on-disk layout is simple:

    calendars/day.txt                 one trading date per line
    instruments/csi300.txt            CODE <tab> first_date <tab> last_date   (one row per membership spell)
    features/<code>/<field>.day.bin   float32 array; element 0 is the calendar index of the first value

Prices and volume are adjusted for splits and dividends; ``factor`` converts back (raw price = close / factor).
"""
from __future__ import annotations

import io
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

DATA_URL = "https://github.com/SunsetWolf/qlib_dataset/releases/download/v0/qlib_data_cn_1d_latest.zip"
DEFAULT_DIR = Path("~/.qlib/qlib_data/cn_data").expanduser()
RAW_FIELDS = ("open", "high", "low", "close", "volume", "factor", "change")
OPTIONAL_FIELDS = ("vwap", "amount")          # present in the community dataset (chenditc/investment_data)
RECENT_URL = "https://github.com/chenditc/investment_data/releases/latest/download/qlib_bin.tar.gz"
BENCHMARKS = {"csi300": "SH000300", "csi500": "SH000905", "csi1000": "SH000852"}


@dataclass
class Panel:
    fields: dict[str, pd.DataFrame]      # open, high, low, close, volume, vwap, returns, dollar_volume
    universe: pd.DataFrame               # bool: is the stock an index member on that day
    change: pd.DataFrame                 # close-to-close change of the raw price (used for limit-up/down rules)
    factor: pd.DataFrame                 # adjustment factor (adjusted price / raw price)
    benchmark: pd.Series                 # benchmark index close

    @property
    def dates(self) -> pd.DatetimeIndex:
        return self.fields["close"].index

    @property
    def stocks(self) -> pd.Index:
        return self.fields["close"].columns


def download(target: Path = DEFAULT_DIR, url: str = DATA_URL) -> Path:
    """Download and unpack the dataset (about 200 MB) if it is not already there."""
    target = Path(target).expanduser()
    if (target / "calendars" / "day.txt").exists():
        return target
    target.mkdir(parents=True, exist_ok=True)
    print(f"downloading {url} ...")
    with urllib.request.urlopen(url) as r:
        blob = r.read()
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        z.extractall(target)
    return target


def _read_bin(path: Path, n_days: int) -> np.ndarray:
    out = np.full(n_days, np.nan, dtype=np.float32)
    if path.exists():
        raw = np.fromfile(path, dtype="<f4")
        if len(raw) > 1:
            start = int(raw[0])
            vals = raw[1:1 + max(n_days - start, 0)]
            out[start:start + len(vals)] = vals
    return out


def _derive(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    f = {k: raw[k] for k in ("open", "high", "low", "close", "volume")}
    proxy = (f["high"] + f["low"] + f["close"]) / 3.0
    if "vwap" in raw and raw["vwap"].notna().any().any():
        v = raw["vwap"]
        ok = (v >= f["low"] * 0.999) & (v <= f["high"] * 1.001)          # reject vwap outside the day's range
        f["vwap"] = v.where(ok, proxy)
    else:
        f["vwap"] = proxy
    f["returns"] = f["close"] / f["close"].shift(1) - 1.0
    if "amount" in raw and raw["amount"].notna().any().any():
        f["dollar_volume"] = raw["amount"]
    else:
        f["dollar_volume"] = f["close"] * f["volume"]
    return f


def load_qlib(root: Path = DEFAULT_DIR, market: str = "csi300", benchmark: str | None = None,
              start: str = "2005-01-01", end: str | None = None, cache: bool = True) -> Panel:
    """Load every stock that was ever a member of ``market`` over [start, end]."""
    root = Path(root).expanduser()
    benchmark = benchmark or BENCHMARKS.get(market, "SH000300")
    cache_file = root / f"fagent_{market}_{start}_{end}.pkl"
    if cache and cache_file.exists():
        return pd.read_pickle(cache_file)
    cal = pd.to_datetime(pd.read_csv(root / "calendars" / "day.txt", header=None)[0])
    inst = pd.read_csv(root / "instruments" / f"{market}.txt", sep="\t", header=None, names=["code", "start", "end"],
                       parse_dates=["start", "end"])
    keep = (cal >= pd.Timestamp(start)) & ((cal <= pd.Timestamp(end)) if end else True)
    dates = pd.DatetimeIndex(cal[keep])
    codes = sorted(inst["code"].unique())

    raw = {}
    fields = RAW_FIELDS + tuple(f for f in OPTIONAL_FIELDS if (root / "features" / codes[0].lower() / f"{f}.day.bin").exists())
    for field in fields:
        cols = [_read_bin(root / "features" / c.lower() / f"{field}.day.bin", len(cal))[keep.to_numpy()] for c in codes]
        raw[field] = pd.DataFrame(np.column_stack(cols), index=dates, columns=codes)
    universe = pd.DataFrame(False, index=dates, columns=codes)
    for code, s, e in inst.itertuples(index=False):
        universe.loc[s:e, code] = True
    bench = pd.Series(_read_bin(root / "features" / benchmark.lower() / "close.day.bin", len(cal))[keep.to_numpy()],
                      index=dates, name=benchmark).astype(float)
    panel = Panel(_derive(raw), universe, raw["change"], raw["factor"], bench)
    if cache:
        pd.to_pickle(panel, cache_file)
    return panel


def synthetic(n_days: int = 900, n_stocks: int = 80, seed: int = 0) -> Panel:
    """A small random market for tests and the offline demo.

    Returns carry a weak short-term reversal and a weak low-volatility premium, so that factor mining has
    something to find. It is a toy: numbers produced on it say nothing about real markets.
    """
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2012-01-02", periods=n_days)
    codes = [f"S{i:03d}" for i in range(n_stocks)]
    vol = rng.uniform(0.012, 0.035, n_stocks)
    market = rng.normal(0.0003, 0.01, n_days)
    eps = rng.normal(0, 1, (n_days, n_stocks)) * vol
    ret = np.zeros((n_days, n_stocks))
    for t in range(n_days):
        rev = -0.08 * ret[max(t - 5, 0):t].sum(axis=0) if t else 0.0
        ret[t] = market[t] + rev + (0.02 - vol) * 0.03 + eps[t]
    close = 20 * np.exp(np.cumsum(ret, axis=0)) * rng.uniform(0.5, 2.0, n_stocks)
    rng2 = np.random.default_rng(seed + 1)
    open_ = np.vstack([close[:1], close[:-1]]) * np.exp(rng2.normal(0, 0.004, close.shape))
    high = np.maximum(open_, close) * np.exp(np.abs(rng2.normal(0, 0.006, close.shape)))
    low = np.minimum(open_, close) * np.exp(-np.abs(rng2.normal(0, 0.006, close.shape)))
    volume = np.exp(rng2.normal(14, 0.4, close.shape) + 8 * np.abs(ret))
    mk = lambda a: pd.DataFrame(a.astype(np.float32), index=dates, columns=codes)
    raw = {"open": mk(open_), "high": mk(high), "low": mk(low), "close": mk(close), "volume": mk(volume)}
    universe = pd.DataFrame(True, index=dates, columns=codes)
    universe.iloc[: n_days // 3, : n_stocks // 10] = False          # a few stocks join the index later
    bench = pd.Series(100 * np.exp(np.cumsum(ret.mean(axis=1))), index=dates, name="BENCH")
    return Panel(_derive(raw), universe, mk(ret), mk(np.ones_like(close)), bench)
