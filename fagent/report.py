"""Final evaluation. This is the only code that unlocks the test period, and it is run once.

For each factor library (Alpha20, Alpha158, the LLM agent's final library, the random-search library) it trains
LightGBM with five seeds and reports test-period IC / Rank IC and the top-50 / drop-5 backtest (excess return
over CSI 300 after costs). It also scores every candidate factor the two search methods produced on its own,
which compares the *proposals* independently of the noisy accept/reject step.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import data
from .alpha158 import alpha20, alpha158
from .backtest import summarize, topk_dropout
from .pipeline import Workspace

SEEDS = (0, 1, 2, 3, 4)
COLORS = {"Alpha20": "#8c8c8c", "Alpha158": "#1f3f6e", "FAgent (LLM)": "#c0392b", "Random search": "#c9a227"}


def _evaluate(ws: Workspace, lib: dict[str, str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, preds = [], []
    for s in SEEDS:
        fit = ws.fit(list(lib.values()), list(lib), seed=s)
        preds.append(fit.pred)
        for seg in ("valid", "test"):
            rep = topk_dropout(ws.to_frame(fit.pred, seg), ws.panel)
            rows.append({"seed": s, "segment": seg, **ws.ic(fit.pred, seg), **summarize(rep)})
    ens = np.mean(preds, axis=0)
    curve = topk_dropout(ws.to_frame(ens, "test"), ws.panel)
    return pd.DataFrame(rows), curve


def _candidates(run: dict, ws: Workspace) -> pd.DataFrame:
    out = []
    for t in run["trials"]:
        for c in t["candidates"]:
            if c["status"] != "ok" and c["status"] != "duplicate":
                continue
            col = ws.column(c["expression"])
            out.append({"round": t["round"], "name": c["name"], "expression": c["expression"], "status": c["status"],
                        "accepted": t["accepted"] and c["status"] == "ok",
                        "train_rank_ic": c.get("train_rank_ic"), "valid_rank_ic": c.get("valid_rank_ic"),
                        "test_rank_ic": ws.ic(col, "test")["RankIC"]})
    return pd.DataFrame(out)


def main(args) -> None:
    out = Path(args.out)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    panel = data.load_qlib(Path(args.data))
    ws = Workspace(panel, cache_dir=args.cache)
    runs = {Path(r).name: json.loads((Path(r) / "state.json").read_text()) for r in args.runs}
    libs = {"Alpha20": alpha20(), "Alpha158": alpha158()}
    names = {"llm": "FAgent (LLM)", "random": "Random search"}
    for key, st in runs.items():
        libs[names.get(st["method"], key)] = st["library"]

    ws.test_unlocked = True                                             # <- the one place this happens
    tables, curves = [], {}
    for name, lib in libs.items():
        df, curve = _evaluate(ws, lib)
        df.insert(0, "library", name)
        df.insert(1, "n_factors", len(lib))
        tables.append(df)
        curves[name] = curve
        print(name, len(lib), df[df.segment == "test"][["IC", "RankIC", "ARR", "IR", "MDD"]].mean().round(4).to_dict())
    per_seed = pd.concat(tables, ignore_index=True)
    per_seed.to_csv(out / "metrics_per_seed.csv", index=False)
    cols = ["IC", "ICIR", "RankIC", "RankICIR", "ARR", "IR", "MDD", "turnover"]
    summary = per_seed.groupby(["library", "segment"], sort=False)[cols].agg(["mean", "std"])
    summary.to_csv(out / "metrics_summary.csv")
    pd.DataFrame({k: v["return"] - v["bench"] - v["cost"] for k, v in curves.items()}).to_csv(out / "test_excess_daily.csv")

    cands = pd.concat([_candidates(st, ws).assign(method=st["method"]) for st in runs.values()], ignore_index=True)
    cands.to_csv(out / "candidate_factors.csv", index=False)
    stats = {}
    for m, g in cands[cands.status == "ok"].groupby("method"):
        same_sign = np.sign(g.train_rank_ic) == np.sign(g.test_rank_ic)
        stats[m] = {"n_ok": int(len(g)), "mean_abs_test_rank_ic": float(g.test_rank_ic.abs().mean()),
                    "share_abs_test_rank_ic_gt_0.02": float((g.test_rank_ic.abs() > 0.02).mean()),
                    "share_sign_kept_train_to_test": float(same_sign.mean())}
    trials = {m: {"rounds": len(st["trials"]), "accepted": sum(t["accepted"] for t in st["trials"]),
                  "proposed": sum(len(t["candidates"]) for t in st["trials"]),
                  "invalid": sum(c["status"] == "invalid" for t in st["trials"] for c in t["candidates"]),
                  "duplicate": sum(c["status"] == "duplicate" for t in st["trials"] for c in t["candidates"])}
              for m, st in ((s["method"], s) for s in runs.values())}
    json.dump({"test_period": list(ws.splits.test), "seeds": list(SEEDS), "search": trials, "candidates": stats},
              open(out / "summary.json", "w"), indent=1)
    print(json.dumps({"search": trials, "candidates": stats}, indent=1))
    _figures(out / "figures", curves, runs, names)


def _figures(path: Path, curves: dict, runs: dict, names: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=160)
    for name, c in curves.items():
        ex = (c["return"] - c["bench"] - c["cost"]).cumsum()
        ax.plot(ex.index, ex.values * 100, label=name, color=COLORS.get(name), lw=1.6 if "LLM" in name else 1.2)
    ax.axhline(0, color="#999", lw=0.8)
    ax.set_ylabel("cumulative excess return over CSI 300, after costs (%)")
    ax.set_title("Test period 2017-01 to 2020-07 (never seen during search); 5-seed ensemble", fontsize=10)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path / "test_excess_return.png")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), dpi=160)
    for st in runs.values():
        name = names.get(st["method"], st["method"])
        best = [st["baseline"]]
        for t in st["trials"]:
            best.append(t["metrics"] if t["accepted"] else best[-1])
        r = np.arange(len(best))
        axes[0].step(r, [b["IC"] for b in best], where="post", label=name, color=COLORS.get(name))
        axes[1].step(r, [b["ARR"] * 100 for b in best], where="post", label=name, color=COLORS.get(name))
    axes[0].set_title("best validation IC so far", fontsize=10)
    axes[1].set_title("best validation excess return so far (%)", fontsize=10)
    from matplotlib.ticker import MaxNLocator
    for a in axes:
        a.set_xlabel("round")
        a.xaxis.set_major_locator(MaxNLocator(integer=True))
    axes[0].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path / "search_progress.png")
    plt.close(fig)
