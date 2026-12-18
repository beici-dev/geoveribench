"""Command-line interface for GeoVeriBench."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .graders import grade_response
from .runner import ModelSpec, run_evaluation
from .tasks import load_answer, load_tasks, task_by_id


def _parse_model(s: str) -> ModelSpec:
    # provider/model#variant or provider/model
    variant = None
    if "#" in s:
        s, variant = s.split("#", 1)
    if "/" not in s:
        raise argparse.ArgumentTypeError("model must be provider/model[#variant]")
    provider, model_id = s.split("/", 1)
    return ModelSpec(provider=provider, id=model_id, variant=variant)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="geoveribench", description="Verifiable AI benchmark for geoscience")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="list tasks")

    pr = sub.add_parser("run", help="evaluate models")
    pr.add_argument("--model", action="append", required=True, type=_parse_model, help="provider/model[#variant]")
    pr.add_argument("--adapter", choices=["opencode", "openai"], default="opencode")
    pr.add_argument("--task", action="append", help="restrict to task id(s)")
    pr.add_argument("--out", type=Path, default=Path("results"))
    pr.add_argument("--cli", help="path to OpenCode CLI")
    pr.add_argument("--delay", type=float, default=0.2)
    pr.add_argument("--timeout", type=int, default=60, help="per-request timeout in seconds")
    pr.add_argument("--concurrency", type=int, default=1, help="parallel model requests")
    pr.add_argument("--repeats", type=int, default=1, help="independent repeated runs per model/task")
    pr.add_argument("--retries", type=int, default=0, help="retry calls for HTTP transport errors only (default 0)")
    pr.add_argument("--reference", action="store_true", help="use frozen reference answers (smoke test)")

    pg = sub.add_parser("grade", help="grade a single response")
    pg.add_argument("task_id")
    pg.add_argument("--response", help="response text; if omitted read stdin")
    pg.add_argument("--debug", action="store_true", help="include expected values in per-check output")

    sub.add_parser("leaderboard", help="print latest leaderboard")

    args = p.parse_args(argv)
    if args.cmd == "list":
        for t in load_tasks():
            print(f"{t.id}\t{t.track}\t{t.difficulty}\t{t.title}")
        return 0
    if args.cmd == "run":
        payload = run_evaluation(
            models=args.model,
            adapter=args.adapter,
            task_ids=args.task,
            out_dir=args.out,
            cli=args.cli,
            delay=args.delay,
            reference=args.reference,
            timeout=args.timeout,
            concurrency=args.concurrency,
            repeats=args.repeats,
            retries=args.retries,
        )
        print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "grade":
        text = args.response if args.response is not None else sys.stdin.read()
        answer = load_answer(args.task_id)
        g = grade_response(text, answer)
        print(json.dumps(g.to_dict(include_expected=args.debug), ensure_ascii=False, indent=2))
        return 0 if g.score > 0 else 1
    if args.cmd == "leaderboard":
        pth = Path("results/leaderboard.json")
        if not pth.exists():
            print("no leaderboard yet; run `geoveribench run` first", file=sys.stderr)
            return 1
        print(pth.read_text(encoding="utf-8"))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
