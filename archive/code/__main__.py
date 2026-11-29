"""Command line.

  python -m fagent download                                  fetch the dataset (~200 MB) to ~/.qlib/qlib_data/cn_data
  python -m fagent baselines                                 Alpha20 and Alpha158 (validation only)
  python -m fagent prompt   --run runs/llm                   write the prompt for the next round of the LLM agent
  python -m fagent respond  --run runs/llm --file reply.txt  evaluate the model's reply and record the round
  python -m fagent auto     --run runs/llm --rounds 10       same, calling an LLM API (see fagent/llm.py)
  python -m fagent random   --run runs/random --rounds 20    random-search control arm
  python -m fagent report   --runs runs/llm runs/random      unlock the test period once and write results/
  python -m fagent demo                                      offline end-to-end check on synthetic data
"""
from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path

warnings.filterwarnings("ignore", category=RuntimeWarning)


def _workspace(args):
    from . import data
    from .pipeline import Workspace
    panel = data.load_qlib(Path(args.data))
    return Workspace(panel, cache_dir=args.cache)


def _show(trial: dict) -> None:
    print(f"round {trial['round']}: {'ACCEPTED' if trial['accepted'] else 'rejected'}  {trial['hypothesis'][:100]}")
    for c in trial["candidates"]:
        print(f"   [{c['status']:9s}] {c['name']}: {c['expression']}  {c.get('error', '')}")
    if trial["metrics"]:
        m = trial["metrics"]
        print(f"   valid IC {m['IC']:.4f}  RankIC {m['RankIC']:.4f}  ARR {m['ARR']:+.2%}  IR {m['IR']:.2f}  ({trial['seconds']}s)")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="fagent")
    ap.add_argument("command", choices=["download", "baselines", "prompt", "respond", "auto", "random", "report", "demo"])
    ap.add_argument("--run", default="archive/v1/runs/llm")
    ap.add_argument("--runs", nargs="*", default=["archive/v1/runs/llm", "archive/v1/runs/random"])
    ap.add_argument("--file")
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--data", default="~/.qlib/qlib_data/cn_data")
    ap.add_argument("--cache", default=".cache/factors")
    ap.add_argument("--out", default="archive/v1/results")
    args = ap.parse_args(argv)

    if args.command == "download":
        from . import data
        print(data.download(Path(args.data)))
        return
    if args.command == "demo":
        from .demo import main as demo
        demo()
        return
    if args.command == "report":
        from .report import main as report
        report(args)
        return

    from . import agent, experiment
    from .alpha158 import alpha20, alpha158
    ws = _workspace(args)

    if args.command == "baselines":
        for name, lib in (("Alpha20", alpha20()), ("Alpha158", alpha158())):
            m, _ = experiment.evaluate_library(ws, lib)
            print(name, json.dumps({k: round(v, 4) for k, v in m.items()}))
        return

    run = agent.Run(args.run)
    if run.state is None:
        run.init("random" if args.command == "random" else "llm", ws)
        print("initialised", args.run, "with Alpha20:", agent._fmt(run.state["best"]))

    if args.command == "random":
        for _ in range(args.rounds):
            _show(agent.random_round(run, ws))
    elif args.command == "prompt":
        path = run.path / "prompts" / f"round_{run.round:02d}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(agent.build_prompt(run))
        print(path)
    elif args.command == "respond":
        text = Path(args.file).read_text()
        rpath = run.path / "responses" / f"round_{run.round:02d}.txt"
        rpath.parent.mkdir(parents=True, exist_ok=True)
        rpath.write_text(text)
        _show(agent.llm_round(run, ws, text))
    elif args.command == "auto":
        from .llm import complete
        for _ in range(args.rounds):
            prompt = agent.build_prompt(run)
            for sub, body in (("prompts", prompt),):
                p = run.path / sub / f"round_{run.round:02d}.md"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(body)
            text = complete(prompt)
            r = run.path / "responses" / f"round_{run.round:02d}.txt"
            r.parent.mkdir(parents=True, exist_ok=True)
            r.write_text(text)
            _show(agent.llm_round(run, ws, text))


if __name__ == "__main__":
    main()
