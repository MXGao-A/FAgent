"""Compare FAgent with the Qlib reference run (scripts/qlib_reference_run.py): backtest and Alpha158 features.

Usage: python scripts/crosscheck_qlib.py <dir with oracle.pkl and alpha158_raw.pkl>
"""
import pickle, json, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
REF = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
from fagent import data, dsl
from fagent.alpha158 import alpha158
from fagent.backtest import topk_dropout, summarize, risk
p = data.load_qlib()
o = pickle.load(open(REF / "oracle.pkl", "rb"))
# 1) backtest: Qlib's own predictions through our simulator
pred = o["pred"].iloc[:, 0] if isinstance(o["pred"], pd.DataFrame) else o["pred"]
score = pred.unstack("instrument")
rep = topk_dropout(score, p)
q = o["report"]
ours_s = {k: round(float(v), 4) for k, v in summarize(rep).items()}
print("ours ", ours_s)
print("qlib ", {"ARR": round(risk(q["return"]-q["bench"]-q["cost"])["annualized_return"],4), "IR": round(risk(q["return"]-q["bench"]-q["cost"])["information_ratio"],4),
                "MDD": round(risk(q["return"]-q["bench"]-q["cost"])["max_drawdown"],4), "ARR_no_cost": round(risk(q["return"]-q["bench"])["annualized_return"],4), "turnover": round(q["turnover"].mean(),4)})
j = rep.join(q, rsuffix="_q", how="inner")
for c in ("return", "cost", "bench", "turnover"):
    d = (j[c] - j[c + "_q"]).abs()
    print(f"  {c:9s} max|diff| {d.max():.2e}  mean|diff| {d.mean():.2e}  corr {j[c].corr(j[c+'_q']):.5f}")
# 2) features
raw = pd.read_pickle(REF / "alpha158_raw.pkl")
raw.columns = [c[1] if isinstance(c, tuple) else c for c in raw.columns]
ev = dsl.Evaluator(p.fields, p.universe)
a = alpha158(); worst = []
sub = raw.loc[(slice("2012-01-01", "2016-12-31"), slice(None)), :]
for name, e in a.items():
    if name not in sub: continue
    ours = ev(e).stack().rename("o")
    ours.index.names = ["datetime", "instrument"]
    both = pd.concat([ours, sub[name].rename("q")], axis=1, join="inner").replace([np.inf,-np.inf],np.nan)
    both = both[both.index.get_level_values(1).isin(sub.index.get_level_values(1).unique())]
    cov_q = both.q.notna().sum(); cov_both = (both.q.notna() & both.o.notna()).sum(); only_o = (both.o.notna() & both.q.isna()).sum()
    m = both.dropna()
    rel = ((m.o - m.q).abs() / (m.q.abs() + 1e-6)).median()
    agree = np.isclose(m.o, m.q, rtol=1e-3, atol=1e-5).mean()
    worst.append((agree * cov_both / max(cov_q, 1), name, rel, len(m), cov_both / max(cov_q,1), only_o / max(cov_q,1)))
    ev._cache.clear()
worst.sort()
print("features compared", len(worst), " mean agreement", round(np.mean([w[0] for w in worst]), 5))
for w in worst[:15]: print("  %-8s agree %.4f  median rel diff %.2e  n=%d  qlib-coverage %.4f  ours-only %.4f" % (w[1], w[0], w[2], w[3], w[4], w[5]))
import json; json.dump([dict(name=w[1], agree=w[0], coverage=w[4], ours_only=w[5]) for w in worst], open(Path(__file__).resolve().parents[1] / "archive" / "v1" / "results" / "qlib_crosscheck_features.json", "w"), indent=1)

qex = q["return"] - q["bench"] - q["cost"]
bt = {"fagent": ours_s, "qlib": {"ARR": round(float(risk(qex)["annualized_return"]), 4), "IR": round(float(risk(qex)["information_ratio"]), 4),
      "MDD": round(float(risk(qex)["max_drawdown"]), 4), "turnover": round(float(q["turnover"].mean()), 4)},
      "daily_return_corr": round(float(j["return"].corr(j["return_q"])), 5),
      "features": {"compared": len(worst), "agree_99pct": int(sum(w[0] >= 0.99 for w in worst))}}
json.dump(bt, open(Path(__file__).resolve().parents[1] / "archive" / "v1" / "results" / "qlib_crosscheck.json", "w"), indent=1)
print(bt)
