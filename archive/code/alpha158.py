"""Alpha158 - Qlib's standard price-volume feature set - written in FAgent's expression language.

It is the baseline every mined factor library is compared against, and the seed library the agents start from
(``ALPHA20``, the 20-factor subset RD-Agent starts from). ``VWAP0`` is left out because the public dataset has
no VWAP field (it is all-NaN in Qlib too), which leaves 157 features.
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
