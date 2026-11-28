"""A small, safe expression language for cross-sectional price-volume factors.

Expressions are written in function-call syntax, e.g.

    rank(ts_mean(returns, 5)) - rank(ts_std(returns, 60))

and parsed with Python's ``ast`` module against a whitelist, so nothing but the
operators below can run. Every time-series operator looks strictly backwards
(windows and delays are positive integer literals), which makes look-ahead
impossible by construction: the value on day t depends only on data up to day t.

All operators act on panels (DataFrames indexed by date, one column per stock).
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

MAX_WINDOW = 252
VERSION = 4              # bump when operator semantics change (invalidates factor caches)
FIELDS = ("open", "high", "low", "close", "volume", "vwap", "returns", "dollar_volume",
          "limit_up", "limit_down", "suspended", "age", "mkt_ret", "mkt_breadth", "index_ret")


class DSLError(ValueError):
    """Raised for anything outside the language: unknown names, bad arity, bad windows."""


@dataclass(frozen=True)
class Node:
    op: str                 # operator name, "field", or "const"
    args: tuple = ()        # child Nodes, or (name,) for a field, or (value,) for a const

    def __str__(self) -> str:
        return to_string(self)


# --------------------------------------------------------------------------- operators
def _safe(df: pd.DataFrame) -> pd.DataFrame:
    return df.replace([np.inf, -np.inf], np.nan)


def _div(a, b):
    b = b.where(b != 0) if isinstance(b, pd.DataFrame) else (np.nan if b == 0 else b)
    return _safe(a / b)


def _roll(x: pd.DataFrame, d: int):
    """Rolling window that skips missing days (suspensions), as Qlib does (``min_periods=1``)."""
    return x.rolling(d, min_periods=1)


def _decay_linear(x: pd.DataFrame, d: int) -> pd.DataFrame:
    """Linearly weighted moving average (weight d on today, 1 on the oldest day), skipping missing days."""
    num = pd.DataFrame(0.0, index=x.index, columns=x.columns)
    den = num.copy()
    for lag in range(d):
        xs = x.shift(lag)
        w = float(d - lag)
        num = num + xs.fillna(0.0) * w
        den = den + xs.notna() * w
    return num / den.where(den > 0)


def _ts_argext(x: pd.DataFrame, d: int, which: str) -> pd.DataFrame:
    """1-based position of the window maximum/minimum (1 = oldest, d = today) divided by d (Qlib's IdxMax/d).

    Missing days are skipped; an all-missing window gives NaN.
    """
    v = x.to_numpy(dtype=float)
    fill = -np.inf if which == "max" else np.inf
    fn = np.argmax if which == "max" else np.argmin
    pad = np.vstack([np.full((d - 1, v.shape[1]), np.nan), v])          # so early rows get a (shorter) window
    out = np.empty_like(v)
    for c0 in range(0, v.shape[1], 32):                                  # chunk columns to bound memory
        win = np.lib.stride_tricks.sliding_window_view(pad[:, c0:c0 + 32], d, axis=0)
        nan = np.isnan(win)
        idx = fn(np.where(nan, fill, win), axis=-1).astype(float)
        idx[nan.all(axis=-1)] = np.nan
        out[:, c0:c0 + 32] = (idx + 1) / d
    return pd.DataFrame(out, index=x.index, columns=x.columns)


def _ts_reg(x: pd.DataFrame, d: int, what: str) -> pd.DataFrame:
    """Rolling OLS of x on time over the last d days, skipping missing days.

    ``slope``: trend per day; ``rsquare``: R-squared of the fit; ``resi``: residual of the latest point.
    Needs at least 2 valid points (3 for R-squared).
    """
    x = x.astype(float)
    t = pd.DataFrame(np.repeat(np.arange(len(x), dtype=float)[:, None] - len(x) / 2, x.shape[1], axis=1),
                     index=x.index, columns=x.columns)
    ok = x.notna()
    t = t.where(ok)
    n = ok.astype(float).rolling(d, min_periods=1).sum()
    st, sx = t.rolling(d, min_periods=1).sum(), x.rolling(d, min_periods=1).sum()
    stt, sxx = (t * t).rolling(d, min_periods=1).sum(), (x * x).rolling(d, min_periods=1).sum()
    stx = (t * x).rolling(d, min_periods=1).sum()
    vt, vx, cov = n * stt - st * st, n * sxx - sx * sx, n * stx - st * sx
    slope = (cov / vt.where(vt > 1e-9)).where(n >= 2)
    if what == "slope":
        return slope
    if what == "resi":
        return x - (sx / n + slope * (t - st / n))
    return _safe(cov * cov / (vt * vx).where(vx > 1e-20 * n * n)).clip(0, 1).where(n >= 3)


def _where(cond, a, b):
    out = np.where(cond.to_numpy() > 0, a, b).astype(float)
    return pd.DataFrame(out, index=cond.index, columns=cond.columns).where(cond.notna())


def _ts_skew(x: pd.DataFrame, d: int) -> pd.DataFrame:
    """Rolling sample skewness from raw moments, skipping missing days (needs >= 3 values).

    pandas' own rolling skew is not used: after a long run of missing values (a suspension) it returns NaN for
    the rest of the series."""
    x = x.astype(float)
    n = _roll(x.notna().astype(float).where(x.notna()), d).count()
    m1, m2, m3 = _roll(x, d).mean(), _roll(x * x, d).mean(), _roll(x ** 3, d).mean()
    mu2 = m2 - m1 ** 2
    mu3 = m3 - 3 * m1 * m2 + 2 * m1 ** 3
    g1 = mu3 / mu2.where(mu2 > 1e-14) ** 1.5
    return _safe(g1 * np.sqrt(n * (n - 1)) / (n - 2)).where(n >= 3)


def _cs_rank(x):   return x.rank(axis=1, pct=True) - 0.5
def _cs_zscore(x): return _safe(x.sub(x.mean(axis=1), axis=0).div(x.std(axis=1), axis=0))
def _cs_demean(x): return x.sub(x.mean(axis=1), axis=0)
def _cs_scale(x):  return _safe(x.div(x.abs().sum(axis=1), axis=0))


# name -> (signature, implementation).
# Signature letters: x = expression, v = expression or constant, d = window, c = constant.
OPS: dict[str, tuple[str, Callable]] = {
    # element-wise
    "abs": ("x", lambda x: x.abs()),
    "sign": ("x", lambda x: np.sign(x)),
    "log": ("x", lambda x: np.log(x.where(x > 0))),
    "sqrt": ("x", lambda x: np.sqrt(x.where(x >= 0))),
    "signed_power": ("xc", lambda x, c: np.sign(x) * x.abs() ** c),
    "max": ("xv", lambda a, b: np.maximum(a, b)),
    "min": ("xv", lambda a, b: np.minimum(a, b)),
    "clip": ("xcc", lambda x, lo, hi: x.clip(lo, hi)),
    "where": ("xvv", _where),
    # time series (look backwards only)
    "delay": ("xd", lambda x, d: x.shift(d)),
    "delta": ("xd", lambda x, d: x - x.shift(d)),
    "pct_change": ("xd", lambda x, d: _div(x, x.shift(d)) - 1.0),
    "ts_mean": ("xd", lambda x, d: _roll(x, d).mean()),
    "ts_sum": ("xd", lambda x, d: _roll(x, d).sum().where(_roll(x, d).count() > 0)),
    "ts_std": ("xd", lambda x, d: _roll(x, d).std()),
    "ts_min": ("xd", lambda x, d: _roll(x, d).min()),
    "ts_max": ("xd", lambda x, d: _roll(x, d).max()),
    "ts_median": ("xd", lambda x, d: _roll(x, d).median()),
    "ts_rank": ("xd", lambda x, d: _roll(x, d).rank(pct=True).where(x.notna())),
    "ts_zscore": ("xd", lambda x, d: _div(x - _roll(x, d).mean(), _roll(x, d).std())),
    "ts_skew": ("xd", lambda x, d: _ts_skew(x, d)),
    "ts_quantile": ("xdc", lambda x, d, q: _roll(x, d).quantile(min(max(q, 0.0), 1.0))),
    "ts_slope": ("xd", lambda x, d: _ts_reg(x, d, "slope")),
    "ts_rsquare": ("xd", lambda x, d: _ts_reg(x, d, "rsquare")),
    "ts_resi": ("xd", lambda x, d: _ts_reg(x, d, "resi")),
    "ts_argmax": ("xd", lambda x, d: _ts_argext(x, d, "max")),
    "ts_argmin": ("xd", lambda x, d: _ts_argext(x, d, "min")),
    "ts_corr": ("xxd", lambda a, b, d: _safe(_roll(a, d).corr(b)).clip(-1, 1)),
    "ts_cov": ("xxd", lambda a, b, d: _roll(a, d).cov(b)),
    "decay_linear": ("xd", _decay_linear),
    "ema": ("xd", lambda x, d: x.ewm(span=d, min_periods=1, adjust=False, ignore_na=True).mean().where(_roll(x, d).count() > 0)),
    # cross-sectional (within each day)
    "rank": ("x", _cs_rank),
    "zscore": ("x", _cs_zscore),
    "demean": ("x", _cs_demean),
    "scale": ("x", _cs_scale),
}
CS_OPS = ("rank", "zscore", "demean", "scale")
MIN_WINDOW = {"ts_slope": 3, "ts_rsquare": 3, "ts_resi": 3, "ts_quantile": 2, "ts_std": 2, "ts_zscore": 2, "ts_corr": 3, "ts_cov": 3, "ts_skew": 3, "ts_rank": 2, "ts_argmax": 2, "ts_argmin": 2}

_BIN = {ast.Add: "add", ast.Sub: "sub", ast.Mult: "mul", ast.Div: "div"}
_CMP = {ast.Gt: "gt", ast.Lt: "lt", ast.GtE: "ge", ast.LtE: "le"}
_INFIX = {"add": "+", "sub": "-", "mul": "*", "div": "/", "gt": ">", "lt": "<", "ge": ">=", "le": "<="}


# --------------------------------------------------------------------------- parsing
def parse(expr: str) -> Node:
    """Parse an expression string into a Node tree, or raise DSLError."""
    if not isinstance(expr, str) or not expr.strip():
        raise DSLError("empty expression")
    if len(expr) > 600:
        raise DSLError("expression too long")
    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError as e:
        raise DSLError(f"syntax error: {e.msg}") from None
    node = _convert(tree.body)
    if node.op == "const":
        raise DSLError("expression is a constant")
    if not fields_used(node):
        raise DSLError("expression uses no data field")
    return node


def _const(n: ast.AST) -> float | None:
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
        return float(n.value)
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
        v = _const(n.operand)
        return None if v is None else -v
    return None


def _convert(n: ast.AST) -> Node:
    c = _const(n)
    if c is not None:
        return Node("const", (c,))
    if isinstance(n, ast.Name):
        if n.id not in FIELDS:
            raise DSLError(f"unknown field '{n.id}'")
        return Node("field", (n.id,))
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
        child = _convert(n.operand)
        return child if isinstance(n.op, ast.UAdd) else Node("neg", (child,))
    if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
        l, r = _convert(n.left), _convert(n.right)
        if l.op == r.op == "const":                                   # fold constant arithmetic
            a, b = l.args[0], r.args[0]
            if isinstance(n.op, ast.Div) and b == 0:
                raise DSLError("division by zero")
            return Node("const", ({"add": a + b, "sub": a - b, "mul": a * b}.get(_BIN[type(n.op)], a / b if b else 0.0),))
        return Node(_BIN[type(n.op)], (l, r))
    if isinstance(n, ast.Compare) and len(n.ops) == 1 and type(n.ops[0]) in _CMP:
        l, r = _convert(n.left), _convert(n.comparators[0])
        if l.op == r.op == "const":
            raise DSLError("comparison between two constants")
        return Node(_CMP[type(n.ops[0])], (l, r))
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and not n.keywords:
        name = n.func.id
        if name not in OPS:
            raise DSLError(f"unknown operator '{name}'")
        sig = OPS[name][0]
        if len(n.args) != len(sig):
            raise DSLError(f"{name} takes {len(sig)} argument(s), got {len(n.args)}")
        args = []
        for kind, a in zip(sig, n.args):
            if kind == "v":
                args.append(_convert(a))
            elif kind == "x":
                child = _convert(a)
                if child.op == "const":
                    raise DSLError(f"{name}: expected an expression, got a constant")
                args.append(child)
            else:
                v = _const(a)
                if v is None:
                    raise DSLError(f"{name}: window/constant arguments must be numeric literals")
                if kind == "d":
                    lo = MIN_WINDOW.get(name, 1)
                    if v != int(v) or not (lo <= v <= MAX_WINDOW):
                        raise DSLError(f"{name}: window must be an integer in [{lo}, {MAX_WINDOW}], got {v:g}")
                    v = int(v)
                args.append(Node("const", (v,)))
        return Node(name, tuple(args))
    raise DSLError(f"unsupported syntax: {type(n).__name__}")


# --------------------------------------------------------------------------- inspection
def to_string(n: Node) -> str:
    """Canonical text form (used for de-duplication and caching)."""
    if n.op == "field":
        return n.args[0]
    if n.op == "const":
        return f"{n.args[0]:g}"
    if n.op == "neg":
        return f"-({to_string(n.args[0])})"
    if n.op in _INFIX:
        return f"({to_string(n.args[0])} {_INFIX[n.op]} {to_string(n.args[1])})"
    return f"{n.op}({', '.join(to_string(a) for a in n.args)})"


def subtrees(n: Node):
    yield n
    for a in n.args:
        if isinstance(a, Node):
            yield from subtrees(a)


def size(n: Node) -> int:
    return sum(1 for _ in subtrees(n))


def depth(n: Node) -> int:
    kids = [a for a in n.args if isinstance(a, Node)]
    return 1 + (max(depth(k) for k in kids) if kids else 0)


def fields_used(n: Node) -> set[str]:
    return {s.args[0] for s in subtrees(n) if s.op == "field"}


def max_lookback(n: Node) -> int:
    """Upper bound on how many past days the expression needs."""
    kids = [a for a in n.args if isinstance(a, Node) and a.op != "const"]
    below = max((max_lookback(k) for k in kids), default=0)
    if n.op in OPS and "d" in OPS[n.op][0]:
        d = int(n.args[OPS[n.op][0].index("d")].args[0])
        return below + d
    return below


def similarity(a: Node, b: Node) -> float:
    """Structural similarity in [0, 1]: size of the largest shared subtree over the smaller tree."""
    sa = {to_string(s): size(s) for s in subtrees(a) if s.op not in ("const", "field")}
    sb = {to_string(s) for s in subtrees(b) if s.op not in ("const", "field")}
    common = [sz for k, sz in sa.items() if k in sb]
    return max(common, default=0) / max(min(size(a), size(b)), 1)


# --------------------------------------------------------------------------- evaluation
class Evaluator:
    """Evaluates expressions on a panel of fields, caching shared sub-expressions."""

    def __init__(self, fields: dict[str, pd.DataFrame], universe: pd.DataFrame | None = None, cache_size: int = 64):
        missing = [f for f in FIELDS if f not in fields]
        if missing:
            raise ValueError(f"panel is missing fields: {missing}")
        self.fields = fields
        self.universe = universe          # bool panel: cross-sectional operators only see members
        self._cache: dict[str, pd.DataFrame] = {}
        frame_bytes = 8 * fields["close"].size                  # intermediate results are float64 frames
        import os
        budget = float(os.environ.get("FAGENT_EVAL_CACHE_GB", "1.0")) * 1e9     # keep the cache under this budget
        self._cache_size = max(4, min(cache_size, int(budget // max(frame_bytes, 1))))

    def __call__(self, expr: str | Node) -> pd.DataFrame:
        node = parse(expr) if isinstance(expr, str) else expr
        return _safe(self._eval(node))

    def _eval(self, n: Node):
        if n.op == "const":
            return n.args[0]
        if n.op == "field":
            return self.fields[n.args[0]]
        key = to_string(n)
        if key in self._cache:
            return self._cache[key]
        a = [self._eval(x) for x in n.args]
        if n.op == "neg":
            out = -a[0]
        elif n.op == "add":
            out = a[0] + a[1]
        elif n.op == "sub":
            out = a[0] - a[1]
        elif n.op == "mul":
            out = a[0] * a[1]
        elif n.op == "div":
            out = _div(a[0], a[1]) if isinstance(a[0], pd.DataFrame) else _safe(a[0] / a[1].where(a[1] != 0))
        elif n.op in ("gt", "lt", "ge", "le"):
            cmp = {"gt": np.greater, "lt": np.less, "ge": np.greater_equal, "le": np.less_equal}[n.op]
            l, r = a
            ref = l if isinstance(l, pd.DataFrame) else r
            valid = (l.notna() if isinstance(l, pd.DataFrame) else True) & (r.notna() if isinstance(r, pd.DataFrame) else True)
            out = pd.DataFrame(cmp(l, r), index=ref.index, columns=ref.columns).astype(float).where(valid)
        else:
            if n.op in CS_OPS and self.universe is not None:
                a[0] = a[0].where(self.universe)
            out = OPS[n.op][1](*a)
        if len(self._cache) >= self._cache_size:
            self._cache.pop(next(iter(self._cache)))
        self._cache[key] = out
        return out


def reference() -> str:
    """Human/LLM-readable description of the language (used verbatim in prompts)."""
    return """FIELDS (daily, per stock; prices and volume are split- and dividend-adjusted)
  open, high, low, close, volume, returns (close-to-close), vwap (volume-weighted average price),
  dollar_volume (traded value)
  limit_up, limit_down   1 if the stock closed at its daily price limit (10%, 20% for ChiNext / STAR), else 0
  suspended              1 if the stock did not trade that day, else 0
  age                    trading days since the stock's first trade
MARKET FIELDS (one value per day, the same for every stock; combine with stock fields, e.g. ts_corr)
  mkt_ret                equal-weighted average return of the pool's members
  mkt_breadth            fraction of the pool's members that rose
  index_ret              return of the pool's benchmark index

OPERATORS  (x, y = expressions; d = integer window in trading days, at most 252; c = numeric constant)
  arithmetic      x + y, x - y, x * y, x / y, -x, comparisons x > y, x < y (give 1 or 0)
  element-wise    abs(x) sign(x) log(x) sqrt(x) signed_power(x, c) max(x, y) min(x, y) clip(x, c_lo, c_hi)
                  where(cond, x, y)
  time series     delay(x, d) delta(x, d) pct_change(x, d)
                  ts_mean(x, d) ts_sum(x, d) ts_std(x, d) ts_min(x, d) ts_max(x, d) ts_median(x, d)
                  ts_rank(x, d) ts_zscore(x, d) ts_skew(x, d) ts_quantile(x, d, c) ts_argmax(x, d) ts_argmin(x, d)
                  ts_slope(x, d) ts_rsquare(x, d) ts_resi(x, d)      (rolling regression of x on time)
                  ts_corr(x, y, d) ts_cov(x, y, d) decay_linear(x, d) ema(x, d)
  cross-section   rank(x) zscore(x) demean(x) scale(x)      (across index members within each day)

All time-series operators use only the current day and the d-1 days before it; there is no way to
reference future data. Missing days (suspensions) inside a window are skipped. Windows and constants
must be literals."""
