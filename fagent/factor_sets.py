"""Fixed factor sets written in FAgent's expression language.

- ``alpha158_full()``: Qlib's Alpha158, the standard price-volume feature set; the baseline every mined library is
  compared with, and the set mined factors are added to ("Alpha158 + LLM"). ``alpha158()`` omits VWAP0 for data
  without a VWAP field.
- ``ALPHA158_20``: the 20 seed factors QuantaAlpha starts from; every search starts from this library.
- ``alpha20()``: RD-Agent's 20-factor starting set (used by the earlier versions, see archive/).
"""
from __future__ import annotations

WINDOWS = (5, 10, 20, 30, 60)
_UP, _DN, _ABS = "max(close-delay(close,1),0)", "max(delay(close,1)-close,0)", "abs(close-delay(close,1))"
_VUP, _VDN, _VABS = "max(volume-delay(volume,1),0)", "max(delay(volume,1)-volume,0)", "abs(volume-delay(volume,1))"
_WV = "abs(close/delay(close,1)-1)*volume"

_ROLLING = {
    "ROC": "delay(close,{d})/close",
    "MA": "ts_mean(close,{d})/close",
    "STD": "ts_std(close,{d})/close",
    "BETA": "ts_slope(close,{d})/close",
    "RSQR": "ts_rsquare(close,{d})",
    "RESI": "ts_resi(close,{d})/close",
    "MAX": "ts_max(high,{d})/close",
    "MIN": "ts_min(low,{d})/close",
    "QTLU": "ts_quantile(close,{d},0.8)/close",
    "QTLD": "ts_quantile(close,{d},0.2)/close",
    "RANK": "ts_rank(close,{d})",
    "RSV": "(close-ts_min(low,{d}))/(ts_max(high,{d})-ts_min(low,{d})+1e-12)",
    "IMAX": "ts_argmax(high,{d})",
    "IMIN": "ts_argmin(low,{d})",
    "IMXD": "ts_argmax(high,{d})-ts_argmin(low,{d})",
    "CORR": "ts_corr(close,log(volume+1),{d})",
    "CORD": "ts_corr(close/delay(close,1),log(volume/delay(volume,1)+1),{d})",
    "CNTP": "ts_mean(close>delay(close,1),{d})",
    "CNTN": "ts_mean(close<delay(close,1),{d})",
    "CNTD": "ts_mean(close>delay(close,1),{d})-ts_mean(close<delay(close,1),{d})",
    "SUMP": f"ts_sum({_UP},{{d}})/(ts_sum({_ABS},{{d}})+1e-12)",
    "SUMN": f"ts_sum({_DN},{{d}})/(ts_sum({_ABS},{{d}})+1e-12)",
    "SUMD": f"(ts_sum({_UP},{{d}})-ts_sum({_DN},{{d}}))/(ts_sum({_ABS},{{d}})+1e-12)",
    "VMA": "ts_mean(volume,{d})/(volume+1e-12)",
    "VSTD": "ts_std(volume,{d})/(volume+1e-12)",
    "WVMA": f"ts_std({_WV},{{d}})/(ts_mean({_WV},{{d}})+1e-12)",
    "VSUMP": f"ts_sum({_VUP},{{d}})/(ts_sum({_VABS},{{d}})+1e-12)",
    "VSUMN": f"ts_sum({_VDN},{{d}})/(ts_sum({_VABS},{{d}})+1e-12)",
    "VSUMD": f"(ts_sum({_VUP},{{d}})-ts_sum({_VDN},{{d}}))/(ts_sum({_VABS},{{d}})+1e-12)",
}


def alpha158() -> dict[str, str]:
    f = {
        "KMID": "(close-open)/open",
        "KLEN": "(high-low)/open",
        "KMID2": "(close-open)/(high-low+1e-12)",
        "KUP": "(high-max(open,close))/open",
        "KUP2": "(high-max(open,close))/(high-low+1e-12)",
        "KLOW": "(min(open,close)-low)/open",
        "KLOW2": "(min(open,close)-low)/(high-low+1e-12)",
        "KSFT": "(2*close-high-low)/open",
        "KSFT2": "(2*close-high-low)/(high-low+1e-12)",
        "OPEN0": "open/close",
        "HIGH0": "high/close",
        "LOW0": "low/close",
    }
    for name, template in _ROLLING.items():
        for d in WINDOWS:
            f[f"{name}{d}"] = template.format(d=d)
    return f


# The 20 Alpha158 features RD-Agent uses as its starting library ("Alpha 20").
ALPHA20_NAMES = ("RESI5", "WVMA5", "RSQR5", "KLEN", "RSQR10", "CORR5", "CORD5", "CORR10", "ROC60", "RESI10",
                 "VSTD5", "RSQR60", "CORR60", "WVMA60", "STD5", "RSQR20", "CORD60", "CORD10", "CORR20", "KLOW")


def alpha20() -> dict[str, str]:
    a = alpha158()
    return {k: a[k] for k in ALPHA20_NAMES}


def alpha158_full() -> dict[str, str]:
    """All 158 features, including VWAP0 (needs a real VWAP field, as in the recent community dataset)."""
    return {**alpha158(), "VWAP0": "vwap/close"}


# QuantaAlpha's Alpha158(20) seed set (quantaalpha/backtest/factor_loader.py, ALPHA158_20_FACTORS), in FAgent's DSL.
# Not the same 20 as RD-Agent's Alpha20.
ALPHA158_20 = {
    "ROC0": "(close - open) / open",
    "ROC1": "close / delay(close, 1) - 1",
    "ROC5": "(close - delay(close, 5)) / delay(close, 5)",
    "ROC10": "(close - delay(close, 10)) / delay(close, 10)",
    "ROC20": "(close - delay(close, 20)) / delay(close, 20)",
    "VRATIO5": "volume / ts_mean(volume, 5)",
    "VRATIO10": "volume / ts_mean(volume, 10)",
    "VSTD5_RATIO": "ts_std(volume, 5) / ts_mean(volume, 5)",
    "RANGE": "(high - low) / open",
    "VOLATILITY5": "ts_std(close, 5) / close",
    "VOLATILITY10": "ts_std(close, 10) / close",
    "RET_VOL5": "ts_std(close / delay(close, 1) - 1, 5)",
    "RSV5": "(close - ts_min(low, 5)) / (ts_max(high, 5) - ts_min(low, 5) + 1e-12)",
    "RSV10": "(close - ts_min(low, 10)) / (ts_max(high, 10) - ts_min(low, 10) + 1e-12)",
    "HIGH_RATIO5": "close / ts_max(high, 5) - 1",
    "LOW_RATIO5": "close / ts_min(low, 5) - 1",
    "SHADOW_RATIO": "(high - close) / (close - low + 1e-12)",
    "BODY_RATIO": "(close - open) / (high - low + 1e-12)",
    "MA_RATIO5_10": "ts_mean(close, 5) / ts_mean(close, 10) - 1",
    "MA_RATIO10_20": "ts_mean(close, 10) / ts_mean(close, 20) - 1",
}
