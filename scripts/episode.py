"""Run or replay a local engineering probe."""

import argparse
from pathlib import Path

from clingym.env import ClinicalEnv, Registry
from clingym.policies import RandomPolicy, scripted
from clingym.trajectory import record, replay_with_summary


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="cmd", required=True)
    run = commands.add_parser("run")
    run.add_argument("path", type=Path)
    run.add_argument("--case", default="c0001")
    run.add_argument("--seed", type=int, default=7)
    run.add_argument("--policy", choices=["scripted", "random"], default="scripted")
    check = commands.add_parser("replay")
    check.add_argument("path", type=Path)
    check.add_argument("--sha256")
    args = parser.parse_args()
    registry = Registry(Path(__file__).resolve().parents[1] / "data")
    status = "pending"
    if args.cmd == "run":
        env = ClinicalEnv(registry)
        obs, _ = env.reset(args.seed, args.case)
        policy = scripted if args.policy == "scripted" else RandomPolicy(args.seed)
        while True:
            obs, _, terminated, truncated, _ = env.step(policy(obs, registry.catalog()))
            if terminated or truncated:
                break
        print("sha256=" + record(env, args.path, args.policy))
        state = env.state
    else:
        state, summary = replay_with_summary(args.path, registry, args.sha256)
        if summary is not None:
            status = "final"
    print(f"{args.cmd} OK steps={state.step} reason={state.end} scoring={status}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit(f"Episode failed: {exc}") from None
