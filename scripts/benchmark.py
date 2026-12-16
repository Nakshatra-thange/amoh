"""Plan, resume or replay the Phase 5 engineering pilot."""

import argparse
import json
from pathlib import Path

from clingym.evals import ROOT, load, plan
from clingym.evals.metrics import analyze
from clingym.evals.runner import experiment, save


def markdown(results):
    lines = [
        "# Offline engineering pilot",
        "",
        "Synthetic, provisional fixtures. No model performance or clinical inference.",
        "Counts include both repetitions. Accuracy shows pooled keyed counts only.",
        "A dash indicates no eligible denominator. See results.json for exclusions,",
        "weighted estimates, matched sources and family intervals.",
        "",
        "|Split|Control|Condition|Runs|Completed|Truncated|Other|Correct / keyed|",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for split, models in results.items():
        for model, report in models.items():
            for arm, row in report["arms"].items():
                n = row["scheduled"]
                c = row["statuses"].get("completed", 0)
                t = row["statuses"].get("truncated", 0)
                m = row["metrics"]["accuracy"]
                ratio = (
                    f"{int(m['numerator'])}/{m['denominator']}"
                    if m["denominator"]
                    else "—"
                )
                lines.append(f"|{split}|{model}|{arm}|{n}|{c}|{t}|{n - c - t}|{ratio}|")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["plan", "run", "recompute"])
    parser.add_argument(
        "--config", type=Path, default=ROOT / "configs/experiments/offline.json"
    )
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts/pilot")
    args = parser.parse_args()
    cfg = load(args.config)
    frozen = plan(cfg)
    if args.command == "plan":
        print(
            json.dumps(
                {
                    k: frozen[k]
                    for k in (
                        "blocked",
                        "request_bound",
                        "token_bound",
                        "usd_bound",
                        "config_hash",
                    )
                }
                | {"scheduled": len(frozen["jobs"])},
                indent=2,
            )
        )
        return
    rows = experiment(cfg, args.out, recompute=args.command == "recompute")
    results = analyze(rows)
    save(
        args.out / "results.json",
        dict(
            scope="synthetic engineering only",
            provenance={
                "labels": "provisional",
                "support": "hybrid; unavailable judge",
                "clinical": "unassessed",
                "usage": "offline; no billable tokens",
            },
            config_hash=frozen["config_hash"],
            results=results,
        ),
    )
    (args.out / "report.md").write_text(markdown(results), encoding="utf8")
    print(f"{args.command} OK: {len(rows)} scheduled, {args.out}/report.md")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit(f"Benchmark stopped: {exc}") from None
