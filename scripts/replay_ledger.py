"""Replay a shipped search with the current code and compare every decision with its ledger.

    python scripts/replay_ledger.py runs/csi300_1d/llm --rounds 30
    python scripts/replay_ledger.py runs/csi300_1d/gp --rounds 10
    python scripts/replay_ledger.py runs/csi1000_1d/gp --rounds 1 --full-data

LLM arms are replayed from the saved model replies, random and GP arms by regenerating their proposals. The replay
writes to a temporary folder; the shipped run is not touched.
"""
import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fagent import config, dsl  # noqa: E402
from fagent.mine import arm_workspace, horizon_of  # noqa: E402
from fagent.search import Arm, gp_proposals, llm_round, new_state, random_proposals, run_round  # noqa: E402
from fagent.search.generators import BASE_FIELDS  # noqa: E402
from fagent.workspace import make_workspace  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("run")
ap.add_argument("--rounds", type=int, default=1)
ap.add_argument("--full-data", action="store_true", help="ignore screen_end (see runs/README.md)")
args = ap.parse_args()
old = Arm.open(args.run)
method = Path(args.run).name.split("_")[0]
st = old.state
new = Arm(Path(tempfile.mkdtemp()) / "replay",
          new_state(method, st["pool"], horizon_of(st), st.get("screen_end"), st.get("per_round"), bool(st.get("all_fields"))))
ws = make_workspace(st["pool"], horizon_of(st), threads=1) if args.full_data else arm_workspace(old)
fields = dsl.FIELDS if st.get("all_fields") else BASE_FIELDS
for r in range(1, args.rounds + 1):
    if method == "llm":
        llm_round(new, ws, (Path(args.run) / "responses" / f"round_{r:02d}.txt").read_text())
    elif method == "random":
        run_round(new, ws, random_proposals(new.round, new.per_round, fields), {})
    else:
        run_round(new, ws, gp_proposals(new.ledger, new.round, new.per_round, fields), {})
o = [(c["round"], c["expression"], c["status"]) for c in old.ledger if c["round"] <= args.rounds]
n = [(c["round"], c["expression"], c["status"]) for c in new.ledger]
diff = sum(a != b for a, b in zip(o, n)) + abs(len(o) - len(n))
print(f"{args.run}: {len(n)} candidates replayed, {diff} differ from the ledger")
