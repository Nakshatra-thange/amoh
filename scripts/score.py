"""Offline scoring. No provider calls or fabricated opinions by default."""

import argparse
import json
from pathlib import Path

from clingym.env import Registry
from clingym.rewards import load_config
from clingym.rewards.ledger import finalize, replay_scored


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="operation", required=True)
    score = commands.add_parser("finalize")
    score.add_argument("pending", type=Path)
    score.add_argument("output", type=Path)
    check = commands.add_parser("replay")
    check.add_argument("output", type=Path)
    check.add_argument("--sha256")
    args = parser.parse_args()
    registry = Registry(root / "data")
    if args.operation == "finalize":
        sha, summary = finalize(
            args.pending,
            args.output,
            registry=registry,
            config=load_config(root / "configs/rewards.yaml"),
        )
        print("sha256=" + sha)
    else:
        summary = replay_scored(args.output, registry, args.sha256)
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Scoring failed: {exc}") from None
