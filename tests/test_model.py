import numpy as np

from fagent.model import cs_rank_norm, feature


def test_cs_rank_norm_matches_qlib():
    day = np.array([0, 0, 0, 0, 1, 1])
    v = np.array([3.0, 1.0, 2.0, 2.0, 5.0, -1.0])
    out = cs_rank_norm(v, day)
    pct = np.array([1.0, 0.25, 0.625, 0.625, 1.0, 0.5])
    assert np.allclose(out, (pct - 0.5) * 3.46)


def test_feature_fills_nan_with_zero_and_inf_with_day_mean():
    day = np.array([0, 0, 0, 0])
    v = np.array([np.nan, np.inf, 1.0, 3.0])          # nan -> 0, inf -> mean(0, 1, 3) = 4/3
    out = feature(v, day)
    assert np.argsort(out).tolist() == [0, 2, 1, 3]


def test_open_label_is_open_t1_to_close_th():
    import pandas as pd
    from fagent.data import synthetic
    from fagent.workspace import Workspace
    panel = synthetic(n_stocks=12, n_days=60, seed=3)
    d = panel.dates
    splits = {"train": (str(d[0].date()), str(d[29].date())), "valid": (str(d[30].date()), str(d[59].date()))}
    ws = Workspace(panel, splits, horizon=5, label="open", locked=())
    i = 10
    rows = (ws.day == i)
    j = ws.stock[rows][0]
    c, o = panel.fields["close"].iloc[:, j], panel.fields["open"].iloc[:, j]
    exp = c.iloc[i + 5] / o.iloc[i + 1] - 1
    assert abs(ws.label[rows][0] - exp) < 1e-5
