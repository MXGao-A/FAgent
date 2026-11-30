"""Run a factor search: create an arm, then run rounds of the LLM, random or GP arm.

    python -m fagent mine init    --run runs/csi1000_1d/llm --pool csi1000 --horizon 1d --method llm
    python -m fagent mine prompt  --run runs/csi1000_1d/llm             # write the next prompt to prompts/
    python -m fagent mine respond --run runs/csi1000_1d/llm --file reply.txt
    python -m fagent mine auto    --run runs/csi1000_1d/llm --rounds 30 # same two steps through an LLM API
    python -m fagent mine gp      --run runs/csi1000_1d/gp --rounds 5   # control arms (no LLM)
    python -m fagent mine random  --run runs/csi300_1d/random --rounds 30
"""
from __future__ import annotations

import argparse
from pathlib import Path

from . import config, dsl
from .search import Arm, build_prompt, gp_proposals, llm_round, new_state, random_proposals, run_round
from .search.generators import BASE_FIELDS
from .workspace import make_workspace


def horizon_of(state: dict) -> config.Horizon:
    days, label = state.get("horizon", 1), state.get("label") or "close"
    return next(h for h in config.HORIZONS.values() if h.days == days and h.label == label)


def arm_workspace(arm: Arm, data_dir=config.DATA_DIR, cache=None):
    """The workspace an arm screens on (data cut at ``screen_end`` when the arm has one)."""
    st = arm.state
    return make_workspace(st["pool"], horizon_of(st), data_dir, end=st.get("screen_end"), threads=1, cache=cache)


def show(r: dict) -> None:
    print(f"round {r['round']}: {r['statuses']} accepted={r['accepted']} library={r['library_size']} "
          f"families={r['families']} ({r['seconds']}s)", flush=True)


def write_prompt(arm: Arm) -> Path:
    p = arm.path / "prompts" / f"round_{arm.round:02d}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(build_prompt(arm))
    return p


def respond(arm: Arm, ws, text: str) -> dict:
    rp = arm.path / "responses" / f"round_{arm.round:02d}.txt"
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(text)
    return llm_round(arm, ws, text)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent mine")
    ap.add_argument("command", choices=["init", "prompt", "respond", "auto", "random", "gp"])
    ap.add_argument("--run", required=True, help="arm folder, e.g. runs/csi1000_1d/llm")
    ap.add_argument("--pool", default="csi300", choices=sorted(config.POOL_START))
    ap.add_argument("--horizon", default="1d", choices=sorted(config.HORIZONS))
    ap.add_argument("--method", default="llm", choices=["llm", "random", "gp"])
    ap.add_argument("--per-round", type=int, default=None, help="candidates per round (default 30)")
    ap.add_argument("--all-fields", action="store_true", help="random / GP: also generate from the context fields")
    ap.add_argument("--screen-end", default=None, help="cut the data at this date while screening (faster)")
    ap.add_argument("--rule", default="marginal", choices=["marginal", "correlation"],
                    help="library rule of a new arm (default: marginal value vs Alpha158 + library)")
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--file", help="respond: the model's reply")
    ap.add_argument("--data", default=str(config.DATA_DIR))
    args = ap.parse_args(argv)

    arm = Arm.open(args.run)
    if args.command == "init":
        if arm.state:
            raise SystemExit(f"{args.run} already exists")
        arm.state = new_state(args.method, args.pool, config.HORIZONS[args.horizon], args.screen_end,
                              args.per_round, args.all_fields, rule=args.rule)
        arm.save()
        print("initialised", args.run)
        return
    if not arm.state:
        raise SystemExit(f"{args.run} does not exist; run `mine init` first")
    if args.command == "prompt":
        print(write_prompt(arm))
        return

    ws = arm_workspace(arm, args.data)
    if arm.state.get("rule") == "marginal":
        ws.persist = False                     # candidates stay off the disk cache; accepted factors are written
    if args.command == "respond":
        show(respond(arm, ws, Path(args.file).read_text()))
    elif args.command == "auto":
        from .llm_client import complete
        for _ in range(args.rounds):
            show(respond(arm, ws, complete(write_prompt(arm).read_text())))
    else:
        fields = dsl.FIELDS if arm.state.get("all_fields") else BASE_FIELDS
        for _ in range(args.rounds):
            if args.command == "random":
                props = random_proposals(arm.round, arm.per_round, fields)
            else:
                props = gp_proposals(arm.ledger, arm.round, arm.per_round, fields)
            show(run_round(arm, ws, props, {}))


if __name__ == "__main__":
    main()
