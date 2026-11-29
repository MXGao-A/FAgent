"""Headline figure: test-period excess return of Alpha158 and Alpha158 + mined factors (LightGBM, 5 seeds).

    python scripts/headline_figure.py   ->  results/figures/headline.png
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fagent.evaluate import SEEDS, load_metrics, result_key  # noqa: E402

M = load_metrics()
LIBS = ["Alpha158", "Alpha158 + Random", "Alpha158 + GP", "Alpha158 + LLM"]
LABELS = ["Alpha158", "+ random search", "+ genetic programming", "+ FAgent (LLM)"]
COLORS = ["#9aa3ad", "#c9b37e", "#7fa6c9", "#d0613c"]
PANELS = [("CSI 300, 1-day label", "csi300", "1d"), ("CSI 300, 5-day label", "csi300", "5d"),
          ("CSI 1000, 1-day label", "csi1000", "1d"), ("CSI 1000, 5-day label", "csi1000", "5d")]


def stats(pool, horizon, lib):
    v = [M[k]["test"]["ARR"] for s in SEEDS if (k := result_key("local", pool, horizon, lib, "lgb", s)) in M]
    return (np.mean(v) * 100, np.std(v) * 100) if v else (None, None)


fig, axes = plt.subplots(1, 4, figsize=(13, 3.4))
for ax, (title, pool, h) in zip(axes, PANELS):
    for i, lib in enumerate(LIBS):
        m, sd = stats(pool, h, lib)
        if m is None:
            ax.text(0.2, i, "not run", va="center", fontsize=8, color="#888")
            continue
        ax.barh(i, m, xerr=sd, color=COLORS[i], height=0.65, error_kw=dict(lw=1, capsize=2, ecolor="#444"))
        ax.text(m + sd + 0.3, i, f"{m:.1f}%", va="center", fontsize=8)
    ax.set_yticks(range(4))
    ax.set_yticklabels(LABELS if ax is axes[0] else [""] * 4, fontsize=9)
    ax.invert_yaxis()
    ax.set_title(title, fontsize=10)
    ax.set_xlabel("test excess return / yr, after costs (%)", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlim(0, max(ax.get_xlim()[1], 1) * 1.15)
fig.suptitle("Test 2022-01 .. 2025-12: LightGBM on each library, top-50 TopkDropout, mean ± s.d. of 5 seeds", fontsize=10)
fig.tight_layout()
fig.savefig("results/figures/headline.png", dpi=160)
print("saved")
