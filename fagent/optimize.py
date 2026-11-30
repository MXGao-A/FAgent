"""Search for the best configuration with every choice made on rolling validation over 2019-2021; the test period is
used once, at the end, to report the chosen configuration. The clean period stays locked.

Choices, in order (each made on the validation information ratio, daily excess pooled over 2019-2021):
  1. factor-library rule: Alpha158 alone, or Alpha158 plus one search's candidates (or all searches' candidates
     pooled) accepted by the marginal-value rule at 0.005 or at 0.01 (fagent.marginal);
  2. model: LightGBM settings, and a LightGBM + Ridge blend;
  3. portfolio: number of holdings and replacements per rebalance.

Validation folds: for V in 2019, 2020, 2021 train on 2016 .. V-2, early-stop on V-1, predict V (embargo between
blocks). The mined factors were screened on 2019-2021, which would favour them on these folds, so the libraries of
the folds are rebuilt NESTED: the candidates are re-screened on 2016-2018 only (single-factor screen, then the
marginal rule). Validation picks the RULE; the final library applies the same rule on the original 2019-2021 screen.
Caveat that remains: the LLM proposed its candidates after seeing 2019-2021 feedback.

    python -m fagent optimize prescreen  --pool csi1000 --horizon 1d      # 2016-2018 single-factor stats, resumable
    python -m fagent optimize libraries  --pool csi1000 --horizon 1d      # fold and final libraries per rule
    python -m fagent optimize validate   --pool csi1000 --horizon 1d --stage library|model
    python -m fagent optimize portfolio  --pool csi1000 --horizon 1d
    python -m fagent optimize final      --pool csi1000 --horizon 1d      # test period, 5-seed averaged walk-forward
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, dsl
from .backtest import summarize, topk_dropout
from .factor_sets import ALPHA158_20, alpha158_full
from .marginal import ARMS, Basis, replay_list
from .model import _moments, _block, cs_rank_norm, lgb_fit_predict
from .workspace import make_workspace

OUT = Path("results/optimize")
FOLD_SCREEN = (2016, 2017, 2018)
VALID_YEARS = (2019, 2020, 2021)
SEEDS = (42, 0, 1, 2, 3)
HYPO_STATE = Path(os.environ.get("FAGENT_HYPO", "../fagent-hypothesis/runs")).expanduser()
MODELS = {
    "lgb": {},                                                                   # FAgent's default (QuantaAlpha's)
    "lgb_slow": {"learning_rate": 0.03, "num_leaves": 63, "max_depth": 6, "min_child_samples": 300,
                 "num_boost_round": 1500},
    "lgb_regular": {"learning_rate": 0.05, "num_leaves": 31, "max_depth": 5, "min_child_samples": 500,
                    "colsample_bytree": 0.5, "lambda_l2": 1000.0, "num_boost_round": 1000},
}


# --------------------------------------------------------------------------- helpers
def out_dir(pool: str, horizon: str) -> Path:
    d = OUT / f"{pool}_{horizon}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def workspace(pool: str, horizon: str):
    hz = config.HORIZONS[horizon]
    ws = make_workspace(pool, hz, cache=config.cache_dir(pool, config.POOL_START[pool]))
    yr = pd.DatetimeIndex(ws.dates[ws.day]).year.to_numpy()
    for y in range(2016, 2022):
        ws.segment[f"cal{y}"] = yr == y
    ws.segment["val1921"] = np.isin(yr, VALID_YEARS)
    return ws, hz


def column_nocache(ws, expr: str) -> np.ndarray:
    """A factor column without writing it to the disk cache (the candidate pool is too large to cache)."""
    key = dsl.to_string(dsl.parse(expr))
    if ws._cache_dir is not None:
        import hashlib
        p = ws._cache_dir / (hashlib.sha1(f"v{dsl.VERSION}:{key}".encode()).hexdigest()[:16] + ".npy")
        if p.exists():
            return np.load(p, mmap_mode="r")
    return ws._take(ws.evaluator(key))


def _fname(key: str) -> str:
    import hashlib
    return hashlib.md5(key.encode()).hexdigest()[:16] + ".npy"


class NoCacheBasis(Basis):
    """fagent.marginal.Basis that reads candidate columns without writing them to the disk cache."""

    def zcol(self, expr: str) -> np.ndarray:
        col = np.asarray(column_nocache(self.ws, expr), dtype=np.float64)[self.rows]
        out = np.empty(len(col), np.float32)
        for s in self.slices:
            out[s] = self._z(col[s])
        return out


def load_json(p: Path, default):
    return json.loads(p.read_text()) if p.exists() else default


def save_json(p: Path, obj) -> None:
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float))
    os.replace(tmp, p)


# --------------------------------------------------------------------------- candidate pool
def candidate_pool(pool: str, horizon: str, runs: Path = Path("runs")) -> list[dict]:
    """Every formula any search of this setting proposed (one entry per distinct expression, first proposal kept):
    method, round, expression, and whether it passed the original 2019-2021 single-factor screen."""
    passed = ("accepted", "correlated", "crowded")
    out, seen = [], set()
    search_h = "1d" if pool == "csi300" else horizon                 # CSI 300 was searched on the 1-day label only
    for arm, max_round in ARMS[pool][search_h]:
        path = runs / f"{pool}_{search_h}" / arm / "ledger.jsonl"
        for line in path.read_text().splitlines():
            c = json.loads(line)
            if c["status"] in ("invalid", "too_complex") or (max_round and c["round"] > max_round):
                continue
            e = c["expression"]
            if e in seen:
                continue
            seen.add(e)
            out.append({"method": arm, "round": c["round"], "expression": e, "name": c.get("library_name") or c.get("name"),
                        "passed_1921": c["status"] in passed,
                        "sign_1921": float(np.sign(np.mean(list(c["rank_ic"].values())))) if c.get("rank_ic") else 1.0})
    hs = HYPO_STATE / f"{pool}_{horizon}" / "state.json"                # hypothesis cards (fagent-hypothesis)
    if hs.exists():
        st = json.loads(hs.read_text())
        accepted = {v["expression"] for v in st["library"].values()}
        for rnd in st["rounds"]:
            for card in rnd["cards"]:
                for r in card["realizations"]:
                    e = r["expression"]
                    if "error" in r or r.get("review") == "MISMATCH" or e in seen:
                        continue
                    seen.add(e)
                    out.append({"method": "hypo", "round": rnd["round"], "expression": e, "name": f"{card['id']}_{r['name']}",
                                "passed_1921": e in accepted, "sign_1921": float(r.get("sign", 1.0))})
    return out


# --------------------------------------------------------------------------- 1. prescreen on 2016-2018
def cmd_prescreen(args) -> None:
    ws, _ = workspace(args.pool, args.horizon)
    path = out_dir(args.pool, args.horizon) / "prescreen_2016_2018.json"
    stats = load_json(path, {})
    cands = candidate_pool(args.pool, args.horizon)
    print(f"{len(cands)} candidates, {len(stats)} already screened", flush=True)
    a158 = set(alpha158_full().values())
    for i, c in enumerate(cands):
        e = c["expression"]
        if e in stats or e in a158:
            continue
        try:
            col = np.asarray(column_nocache(ws, e), dtype=float)
            tr = ws.segment["cal2016"] | ws.segment["cal2017"] | ws.segment["cal2018"]
            if np.isnan(col[tr]).mean() > 0.5 or not np.nanstd(col[tr]) > 0:
                stats[e] = {"status": "empty"}
            else:
                ics = [float(ws.daily_ic(col, f"cal{y}", rank=True).mean()) for y in FOLD_SCREEN]
                sign = 1.0 if np.mean(ics) > 0 else -1.0
                ok = all(v * sign > 0 for v in ics) and abs(np.mean(ics)) >= config.RULES.min_ic
                rec = {"rank_ic": [round(v, 4) for v in ics], "sign": sign}
                if ok:                                                    # long-side check, as in fagent.screening
                    lb = []
                    for y in FOLD_SCREEN:
                        m = ws.segment[f"cal{y}"] & np.isfinite(col) & np.isfinite(ws.label)
                        df = pd.DataFrame({"d": ws.day[m], "f": sign * col[m], "y": ws.label[m].astype(float)})
                        q = df.groupby("d")["f"].rank(pct=True)
                        lb.append(float((df[q >= config.RULES.long_quantile].groupby("d")["y"].mean()
                                         - df.groupby("d")["y"].mean()).mean()))
                    ok = np.mean(lb) > 0
                rec["status"] = "passed" if ok else "failed"
                stats[e] = rec
        except Exception as ex:                                              # noqa: BLE001
            stats[e] = {"status": "error", "error": f"{type(ex).__name__}: {ex}"[:200]}
        if len(stats) % 100 == 0:
            save_json(path, stats)
            print(f"  {len(stats)} screened ({sum(v['status'] == 'passed' for v in stats.values())} passed)", flush=True)
    save_json(path, stats)
    print(f"done: {sum(v['status'] == 'passed' for v in stats.values())} of {len(stats)} pass on 2016-2018")


# --------------------------------------------------------------------------- 2. libraries per rule
def rules(pool: str, horizon: str, cands: list[dict]) -> list[tuple[str, tuple[str, ...], float]]:
    methods = sorted({c["method"] for c in cands})
    out = [("Alpha158", (), 0.0)]
    for th, tag in ((0.005, "marginal"), (0.01, "strict")):
        out += [(f"{m} {tag}", (m,), th) for m in methods]
        out.append((f"pooled {tag}", tuple(methods), th))
    return out


def cmd_libraries(args) -> None:
    ws, _ = workspace(args.pool, args.horizon)
    d = out_dir(args.pool, args.horizon)
    cands = candidate_pool(args.pool, args.horizon)
    pre = load_json(d / "prescreen_2016_2018.json", {})
    a158 = alpha158_full()
    seeds20 = set(ALPHA158_20.values())
    libs = {"fold": {}, "final": {}}
    for which, years in (("fold", FOLD_SCREEN), ("final", None)):
        basis = NoCacheBasis(ws, years=years)
        for name, methods, th in rules(args.pool, args.horizon, cands):
            if not methods:
                libs[which][name] = {}
                continue
            if which == "fold":
                pool = [dict(c, sign=pre[c["expression"]]["sign"]) for c in cands
                        if c["method"] in methods and pre.get(c["expression"], {}).get("status") == "passed"]
            else:
                pool = [dict(c, sign=c["sign_1921"]) for c in cands if c["method"] in methods and c["passed_1921"]]
            pool = [c for c in pool if c["expression"] not in seeds20]
            libs[which][name] = replay_list(basis, pool, th, exclude=set(a158.values()))
            print(f"{which:5s} {name:20s} {len(pool):4d} candidates -> {len(libs[which][name])} accepted", flush=True)
    save_json(d / "libraries.json", libs)


def full_library(libs: dict, which: str, name: str) -> dict[str, str]:
    a158 = alpha158_full()
    return a158 | {f"M_{i}": e for i, e in enumerate(libs[which][name].values()) if e not in a158.values()}


# --------------------------------------------------------------------------- 3. validation
def fold_masks(ws, embargo: int):
    dates, tdays = ws.dates[ws.day], ws.dates

    def upto(end):
        i = tdays.searchsorted(end, "right") - embargo
        return tdays[max(i - 1, 0)]

    for v in VALID_YEARS:
        tr = (dates >= pd.Timestamp("2016-01-01")) & (dates <= upto(pd.Timestamp(f"{v - 2}-12-31")))
        es = (dates >= pd.Timestamp(f"{v - 1}-01-01")) & (dates <= upto(pd.Timestamp(f"{v - 1}-12-31")))
        yield v, np.asarray(tr), np.asarray(es), np.asarray(dates.year == v)


def ridge_fit_predict(ws, lib: dict, train, es, pred_mask) -> np.ndarray:
    """Ridge on the same features; penalty chosen by Rank IC on the early-stop block."""
    from .model import RIDGE_GRID, _rank_ic
    exprs = list(lib.values())
    G, b, mu = _moments(ws, exprs, train)
    xv, rv = _block(ws, exprs, es, False)
    best = None
    for a in RIDGE_GRID:
        w = np.linalg.solve(G + a * np.eye(len(b)), b)
        p = np.full(len(ws.day), np.nan)
        p[rv] = (xv - mu.astype(np.float32)) @ w.astype(np.float32)
        ic = _rank_ic(ws, p, es)
        if best is None or ic > best[0]:
            best = (ic, w)
    xs, rs = _block(ws, exprs, pred_mask, False)
    out = np.full(len(ws.day), np.nan)
    out[rs] = (xs - mu.astype(np.float32)) @ best[1].astype(np.float32)
    return out


def score_validation(ws, hz, pred: np.ndarray, topk: int = 50, n_drop: int | None = None) -> dict:
    n_drop = n_drop if n_drop is not None else hz.n_drop
    rep = topk_dropout(ws.to_frame(pred, "val1921"), ws.panel, topk=topk, n_drop=n_drop, deal="open", every=hz.every)
    m = summarize(rep)
    d = ws.daily_ic(pred, "val1921", rank=True)
    m["RankIC"] = float(d.mean())
    m["RankIC_by_year"] = {int(k): round(float(v), 4) for k, v in d.groupby(d.index.year).mean().items()}
    return m


def daily_rank(ws, pred: np.ndarray) -> np.ndarray:
    m = np.isfinite(pred)
    out = np.full(len(pred), np.nan)
    out[m] = cs_rank_norm(pred[m], ws.day[m])
    return out


def cmd_validate(args) -> None:
    ws, hz = workspace(args.pool, args.horizon)
    d = out_dir(args.pool, args.horizon)
    libs = load_json(d / "libraries.json", None)
    res_path = d / "validation.json"
    res = load_json(res_path, {})
    (d / "preds").mkdir(exist_ok=True)
    if args.stage == "library":
        jobs = [(name, "lgb") for name in libs["fold"]]
    else:
        best_lib = choose(res, prefix="library|")[0]
        jobs = [(best_lib, m) for m in MODELS] + [(best_lib, "ridge")]
    for name, model in jobs:
        key = f"{args.stage}|{name}|{model}"
        if key in res:
            continue
        lib = full_library(libs, "fold", name)
        pred = np.full(len(ws.day), np.nan)
        for v, tr, es, pm in fold_masks(ws, hz.days + 1):
            if model == "ridge":
                p = ridge_fit_predict(ws, lib, tr, es, pm)
            else:
                p, _ = lgb_fit_predict(ws, lib, tr, es, [pm], params=dict(MODELS[model], seed=42))
            pred[pm] = p[pm]
        np.save(d / "preds" / _fname(key), pred.astype(np.float32))
        m = score_validation(ws, hz, pred)
        res[key] = {"library": name, "model": model, "n_factors": len(lib), "pred": _fname(key), **m}
        save_json(res_path, res)
        print(f"{key:45s} factors={len(lib):3d}  val IR {m['IR']:.2f}  excess {m['ARR']:.2%}  Rank IC {m['RankIC']:.4f}",
              flush=True)
    if args.stage == "model":                                   # blends of the best LightGBM with Ridge
        best_m = max((k for k in res if k.startswith("model|") and not k.endswith("|ridge") and "+" not in k),
                     key=lambda k: res[k]["IR"])
        rk = next(k for k in res if k.startswith("model|") and k.endswith("|ridge"))
        a = np.load(d / "preds" / res[best_m]["pred"]).astype(float)
        b = np.load(d / "preds" / res[rk]["pred"]).astype(float)
        for w in (0.25, 0.5):
            key = f"model|{res[best_m]['library']}|{res[best_m]['model']}+ridge{w}"
            if key in res:
                continue
            pred = (1 - w) * daily_rank(ws, a) + w * daily_rank(ws, b)
            m = score_validation(ws, hz, pred)
            name = _fname(key)
            np.save(d / "preds" / name, pred.astype(np.float32))
            res[key] = {"library": res[best_m]["library"], "model": f"{res[best_m]['model']}+ridge{w}", "pred": name, **m}
            save_json(res_path, res)
            print(f"{key:45s} val IR {m['IR']:.2f}  excess {m['ARR']:.2%}  Rank IC {m['RankIC']:.4f}", flush=True)


def choose(res: dict, prefix: str) -> tuple[str, str]:
    k = max((k for k in res if k.startswith(prefix)), key=lambda k: res[k]["IR"])
    return res[k]["library"], res[k]["model"]


# --------------------------------------------------------------------------- 4. portfolio
def cmd_portfolio(args) -> None:
    ws, hz = workspace(args.pool, args.horizon)
    d = out_dir(args.pool, args.horizon)
    res = load_json(d / "validation.json", {})
    k = max((k for k in res if k.startswith("model|")), key=lambda k: res[k]["IR"])
    pred = np.load(d / "preds" / res[k]["pred"]).astype(float)
    out = load_json(d / "portfolio.json", {})
    for topk in (30, 50, 100):
        for frac in (0.1, 0.2, 0.4):
            n_drop = max(1, round(topk * frac))
            key = f"{topk}/{n_drop}"
            if key not in out:
                out[key] = score_validation(ws, hz, pred, topk, n_drop) | {"topk": topk, "n_drop": n_drop, "from": k}
                save_json(d / "portfolio.json", out)
            print(f"top {topk:3d}, drop {n_drop:2d}:  val IR {out[key]['IR']:.2f}  excess {out[key]['ARR']:.2%}  "
                  f"turnover {out[key]['turnover']:.3f}", flush=True)


# --------------------------------------------------------------------------- 5. final test
def test_masks(ws, embargo: int):
    dates, tdays = ws.dates[ws.day], ws.dates
    test = ws.segment["test"]

    def upto(end):
        i = tdays.searchsorted(end, "right") - embargo
        return tdays[max(i - 1, 0)]

    for y in sorted(set(dates[test].year)):
        tr = (dates >= pd.Timestamp("2016-01-01")) & (dates <= upto(pd.Timestamp(f"{y - 2}-12-31")))
        es = (dates >= pd.Timestamp(f"{y - 1}-01-01")) & (dates <= upto(pd.Timestamp(f"{y - 1}-12-31")))
        yield y, np.asarray(tr), np.asarray(es), np.asarray(test & (dates.year == y))


def walk_forward(ws, hz, lib: dict, model: str, seeds=SEEDS) -> np.ndarray:
    """Seed-averaged walk-forward prediction over the test period (daily ranks averaged across seeds)."""
    base, blend = (model.split("+ridge") + [None])[:2]
    preds = []
    for seed in seeds:
        p = np.full(len(ws.day), np.nan)
        for y, tr, es, pm in test_masks(ws, hz.days + 1):
            q, _ = lgb_fit_predict(ws, lib, tr, es, [pm], params=dict(MODELS[base], seed=seed))
            p[pm] = q[pm]
        preds.append(daily_rank(ws, p))
    pred = np.nanmean(np.vstack(preds), axis=0)
    if blend:
        r = np.full(len(ws.day), np.nan)
        for y, tr, es, pm in test_masks(ws, hz.days + 1):
            r[pm] = ridge_fit_predict(ws, lib, tr, es, pm)[pm]
        w = float(blend)
        pred = (1 - w) * daily_rank(ws, pred) + w * daily_rank(ws, r)
    return pred


def cmd_final(args) -> None:
    ws, hz = workspace(args.pool, args.horizon)
    ws.unlock("test")
    d = out_dir(args.pool, args.horizon)
    res = load_json(d / "validation.json", {})
    libs = load_json(d / "libraries.json", None)
    port = load_json(d / "portfolio.json", {})
    k = max((k for k in res if k.startswith("model|")), key=lambda k: res[k]["IR"])
    lib_name, model = res[k]["library"], res[k]["model"]
    pk = max(port, key=lambda p: port[p]["IR"])
    topk, n_drop = port[pk]["topk"], port[pk]["n_drop"]
    out = load_json(d / "final.json", {})
    configs = {"chosen": (lib_name, model, topk, n_drop),
               "baseline (Alpha158, default model and portfolio)": ("Alpha158", "lgb", 50, hz.n_drop)}
    for label, (ln, mdl, tk, nd) in configs.items():
        if label in out:
            continue
        lib = full_library(libs, "final", ln)
        pred = walk_forward(ws, hz, lib, mdl)
        rep = topk_dropout(ws.to_frame(pred, "test"), ws.panel, topk=tk, n_drop=nd, deal="open", every=hz.every)
        m = summarize(rep)
        dd = ws.daily_ic(pred, "test", rank=True)
        m |= {"RankIC": float(dd.mean()), "RankIC_by_year": {int(a): round(float(b), 4) for a, b in dd.groupby(dd.index.year).mean().items()},
              "library": ln, "n_factors": len(lib), "model": mdl, "topk": tk, "n_drop": nd, "seeds": list(SEEDS)}
        out[label] = m
        save_json(d / "final.json", out)
        print(f"{label:50s} {ln} / {mdl} / top {tk} drop {nd}: test IR {m['IR']:.2f}  excess {m['ARR']:.2%}  "
              f"Rank IC {m['RankIC']:.4f}", flush=True)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent optimize")
    ap.add_argument("cmd", choices=["prescreen", "libraries", "validate", "portfolio", "final"])
    ap.add_argument("--pool", default="csi1000", choices=sorted(ARMS))
    ap.add_argument("--horizon", default="1d", choices=sorted(config.HORIZONS))
    ap.add_argument("--stage", default="library", choices=["library", "model"])
    args = ap.parse_args(argv)
    {"prescreen": cmd_prescreen, "libraries": cmd_libraries, "validate": cmd_validate,
     "portfolio": cmd_portfolio, "final": cmd_final}[args.cmd](args)


if __name__ == "__main__":
    main()
