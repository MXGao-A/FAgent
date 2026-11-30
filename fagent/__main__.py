"""Command line.

    python -m fagent demo                       offline end-to-end run on synthetic data (seconds)
    python -m fagent mine ...                   run a factor search (see fagent/mine.py)
    python -m fagent evaluate ...               final evaluation on the test period (see fagent/evaluate.py)
    python -m fagent summary                    result tables
    python -m fagent portfolio ...              top-k portfolios and score deciles from saved predictions
    python -m fagent select-k                   validation vs test, and the portfolio size chosen on validation
    python -m fagent significance               paired Newey-West tests between libraries
    python -m fagent marginal ...               replay screened candidates with the marginal-value rule
    python -m fagent study2 ...                 study 2: search guided by where the model is wrong
    python -m fagent study2-final ...           study 2: validation and the one test evaluation
    python -m fagent study3 ...                 study 3: six mining years, cluster redundancy, model-based stop
    python -m fagent study3-final ...           study 3: the one test evaluation
"""
from __future__ import annotations

import sys
import warnings

warnings.filterwarnings("ignore", category=RuntimeWarning)

COMMANDS = {
    "demo": "fagent.demo", "mine": "fagent.mine", "evaluate": "fagent.evaluate", "summary": "fagent.analysis.summary",
    "portfolio": "fagent.analysis.portfolio", "select-k": "fagent.analysis.select_k",
    "significance": "fagent.analysis.significance", "marginal": "fagent.marginal",
    "study2": "fagent.study2.search", "study2-final": "fagent.study2.final",
    "study3": "fagent.study3.search", "study3-final": "fagent.study3.final",
}


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        raise SystemExit(0 if len(sys.argv) < 2 else 2)
    import importlib
    mod = importlib.import_module(COMMANDS[sys.argv[1]])
    if sys.argv[1] == "demo":
        mod.main()
    else:
        mod.main(sys.argv[2:])


if __name__ == "__main__":
    main()
