import numpy as np

from fagent.qa import cs_rank_norm, qa_feature


def test_cs_rank_norm_matches_qlib():
    day = np.array([0, 0, 0, 0, 1, 1])
    v = np.array([3.0, 1.0, 2.0, 2.0, 5.0, -1.0])
    out = cs_rank_norm(v, day)
    pct = np.array([1.0, 0.25, 0.625, 0.625, 1.0, 0.5])
    assert np.allclose(out, (pct - 0.5) * 3.46)


def test_qa_feature_fills_nan_with_zero_and_inf_with_day_mean():
    day = np.array([0, 0, 0, 0])
    v = np.array([np.nan, np.inf, 1.0, 3.0])          # nan -> 0, inf -> mean(0, 1, 3) = 4/3
    out = qa_feature(v, day)
    assert np.argsort(out).tolist() == [0, 2, 1, 3]
