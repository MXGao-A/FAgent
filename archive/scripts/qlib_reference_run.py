"""Reference run with Qlib itself: Alpha158 + LightGBM + TopkDropout with RD-Agent's settings.

Optional and NOT used by FAgent. It exists only to check that FAgent's own data reader, features and backtest
reproduce Qlib. Needs `pip install pyqlib "mlflow<2.20"` (Python 3.12). Writes oracle.pkl and alpha158_raw.pkl
into the current directory; then run scripts/crosscheck_qlib.py.
"""
import pickle, json, qlib, pandas as pd
from qlib.utils import init_instance_by_config
from qlib.workflow import R
from qlib.workflow.record_temp import SignalRecord, SigAnaRecord, PortAnaRecord
qlib.init(provider_uri="~/.qlib/qlib_data/cn_data", region="cn")
TR, VA, TE = ("2008-01-01", "2014-12-31"), ("2015-01-01", "2016-12-31"), ("2017-01-01", "2020-08-01")
handler = {"class": "Alpha158", "module_path": "qlib.contrib.data.handler", "kwargs": {
    "start_time": TR[0], "end_time": TE[1], "fit_start_time": TR[0], "fit_end_time": TR[1], "instruments": "csi300",
    "infer_processors": [{"class": "RobustZScoreNorm", "kwargs": {"fields_group": "feature", "clip_outlier": True, "fit_start_time": TR[0], "fit_end_time": TR[1]}},
                         {"class": "Fillna", "kwargs": {"fields_group": "feature"}}],
    "learn_processors": [{"class": "DropnaLabel"}, {"class": "CSZScoreNorm", "kwargs": {"fields_group": "label"}}],
    "label": ["Ref($close, -2)/Ref($close, -1) - 1"]}}
dataset = init_instance_by_config({"class": "DatasetH", "module_path": "qlib.data.dataset", "kwargs": {"handler": handler, "segments": {"train": TR, "valid": VA, "test": TE}}})
model = init_instance_by_config({"class": "LGBModel", "module_path": "qlib.contrib.model.gbdt", "kwargs": dict(
    loss="mse", colsample_bytree=0.8879, learning_rate=0.2, subsample=0.8789, lambda_l1=205.6999, lambda_l2=580.9768, max_depth=8, num_leaves=210, num_threads=2)})
port = {"strategy": {"class": "TopkDropoutStrategy", "module_path": "qlib.contrib.strategy", "kwargs": {"signal": "<PRED>", "topk": 50, "n_drop": 5}},
        "backtest": {"start_time": TE[0], "end_time": TE[1], "account": 100000000, "benchmark": "SH000300",
                     "exchange_kwargs": {"limit_threshold": 0.095, "deal_price": "close", "open_cost": 0.0005, "close_cost": 0.0015, "min_cost": 5}}}
from qlib.contrib.evaluate import backtest_daily, risk_analysis
from qlib.contrib.strategy import TopkDropoutStrategy
model.fit(dataset)
pred = model.predict(dataset)                       # test segment
pred_valid = model.predict(dataset, segment="valid")
label = dataset.prepare("test", col_set="label", data_key="raw")
strategy = TopkDropoutStrategy(signal=pred, topk=50, n_drop=5)
report, positions = backtest_daily(start_time=TE[0], end_time=TE[1], strategy=strategy, account=100000000, benchmark="SH000300",
                                   exchange_kwargs=port["backtest"]["exchange_kwargs"])
ana = {"without_cost": risk_analysis(report["return"] - report["bench"]), "with_cost": risk_analysis(report["return"] - report["bench"] - report["cost"])}
df = pd.concat([pred.rename("score"), label.iloc[:, 0].rename("label")], axis=1).dropna()
ic = df.groupby(level="datetime").apply(lambda d: d["score"].corr(d["label"]))
ric = df.groupby(level="datetime").apply(lambda d: d["score"].corr(d["label"], method="spearman"))
metrics = {"IC": ic.mean(), "ICIR": ic.mean() / ic.std(), "Rank IC": ric.mean(), "Rank ICIR": ric.mean() / ric.std()}
out = {"pred": pred, "pred_valid": pred_valid, "label": label, "report": report, "analysis": ana, "positions": positions,
       "metrics": metrics, "best_iter": model.model.best_iteration}
pos = {str(k.date()): {s: v["amount"] for s, v in p.position.items() if isinstance(v, dict)} | {"cash": p.position["cash"]} for k, p in positions.items()}
out["positions"] = pos
pickle.dump(out, open("oracle.pkl", "wb"))
# raw features for a feature-level comparison
dataset.handler.fetch(col_set="feature", data_key="raw").to_pickle("alpha158_raw.pkl")
print(metrics); print(ana); print("best_iter", out["best_iter"])
