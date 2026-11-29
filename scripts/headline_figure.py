"""Headline figure: test-period excess return of Alpha158 and Alpha158 + mined factors (LightGBM, 5 seeds).

    python scripts/headline_figure.py   ->  results/figures/headline.png
"""
import json
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

r = json.load(open("results/lightgbm/results.json"))


def stats(name, setting):
    base = f"ours|{name}|open{setting}"
    v = [r[k]["test"]["ARR"] for k in r if re.fullmatch(re.escape(base) + r"(\|seed\d)?", k)]
    return (np.mean(v) * 100, np.std(v) * 100) if v else (np.nan, 0)


panels = [
    ("CSI 300, 1-day label", "", ["Alpha158", "Alpha158 + v4 Random", "Alpha158 + v4 GP", "Alpha158 + v4 LLM"]),
    ("CSI 300, 5-day label", "|csi300|open5|every5|drop10",
     ["Alpha158", "Alpha158 + v4 Random", "Alpha158 + v4 GP", "Alpha158 + v4 LLM"]),
    ("CSI 1000, 1-day label", "|csi1000|close1|every1|drop5",
     ["Alpha158", None, "Alpha158 + v5 GP close1 (1000 cand.)", "Alpha158 + v5 LLM close1"]),
    ("CSI 1000, 5-day label", "|csi1000|open5|every5|drop10",
     ["Alpha158", None, "Alpha158 + v5 GP open5 (1000 cand.)", "Alpha158 + v5 LLM open5"]),
]
labels = ["Alpha158", "+ random search", "+ genetic programming", "+ FAgent (LLM)"]
colors = ["#9aa3ad", "#c9b37e", "#7fa6c9", "#d0613c"]
fig, axes = plt.subplots(1, 4, figsize=(13, 3.4), sharey=False)
for ax, (title, s, names) in zip(axes, panels):
    for i, n in enumerate(names):
        if n is None:
            ax.text(0.2, i, "not run", va="center", fontsize=8, color="#888")
            continue
        m, sd = stats(n, s)
        ax.barh(i, m, xerr=sd, color=colors[i], height=0.65, error_kw=dict(lw=1, capsize=2, ecolor="#444"))
        ax.text(m + sd + 0.3, i, f"{m:.1f}%", va="center", fontsize=8)
    ax.set_yticks(range(4))
    ax.set_yticklabels(labels if ax is axes[0] else [""] * 4, fontsize=9)
    ax.invert_yaxis()
    ax.set_title(title, fontsize=10)
    ax.set_xlabel("test excess return / yr, after costs (%)", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlim(0, max(ax.get_xlim()[1], 1) * 1.15)
fig.suptitle("Test 2022-01 .. 2025-12: LightGBM on each library, top-50 TopkDropout, mean ± s.d. of 5 seeds",
             fontsize=10)
fig.tight_layout()
fig.savefig("results/figures/headline.png", dpi=160)
print("saved")
