"""CLI entrypoint for ReplayGate."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from replaygate.vcr import ReplayVCR


def _cmd_init(args: argparse.Namespace) -> int:
    vcr = ReplayVCR(Path(args.repo), session_id=args.session)
    path = vcr.init(reset=args.reset)
    print(f"Initialized ReplayGate cassette at {path}")
    return 0


def _cmd_record(args: argparse.Namespace) -> int:
    vcr = ReplayVCR(Path(args.repo), session_id=args.session)
    parsed_args = json.loads(args.args)
    try:
        parsed_result = json.loads(args.result)
    except json.JSONDecodeError:
        parsed_result = args.result

    frame = vcr.record(
        tool=args.tool,
        args=parsed_args,
        result=parsed_result,
        exit_code=args.exit_code,
        tree_hash=args.tree_hash,
        rolled_back=args.rolled_back,
        ground_passed=args.ground_passed,
    )
    print(f"Recorded frame #{frame.seq}: {frame.tool} ({frame.args_hash})")
    return 0


def _cmd_score(args: argparse.Namespace) -> int:
    vcr = ReplayVCR(Path(args.repo), session_id=args.session)
    report = vcr.score()
    print(json.dumps(report.to_dict(), indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="replaygate",
        description="Deterministic Agent VCR & Regression Harness",
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_init = sub.add_parser("init", help="Initialize a session cassette")
    p_init.add_argument("--repo", default=".")
    p_init.add_argument("--session", default="default")
    p_init.add_argument("--reset", action="store_true")
    p_init.set_defaults(func=_cmd_init)

    p_rec = sub.add_parser("record", help="Record a tool call frame into the cassette")
    p_rec.add_argument("--repo", default=".")
    p_rec.add_argument("--session", default="default")
    p_rec.add_argument("--tool", required=True)
    p_rec.add_argument("--args", default="{}")
    p_rec.add_argument("--result", default="{}")
    p_rec.add_argument("--exit-code", type=int, default=0)
    p_rec.add_argument("--tree-hash", default="")
    p_rec.add_argument("--rolled-back", action="store_true")
    p_rec.add_argument("--ground-passed", type=lambda v: v.lower() == "true", default=None)
    p_rec.set_defaults(func=_cmd_record)

    p_score = sub.add_parser("score", help="Compute deterministic reliability score for a cassette")
    p_score.add_argument("--repo", default=".")
    p_score.add_argument("--session", default="default")
    p_score.set_defaults(func=_cmd_score)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
