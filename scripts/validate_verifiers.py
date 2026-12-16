"""Mechanical comparisons only. No model or clinician labels."""

import json
from pathlib import Path
from time import perf_counter_ns

from clingym.dataset import read_json
from clingym.env import ClinicalEnv, Registry
from clingym.verifiers import mechanical, verify
from clingym.verifiers.judge import Mock, assess, invoke, mock_response, request
from clingym.verifiers.metrics import Submission, metrics

ROOT = Path(__file__).resolve().parents[1]


def run():
    fixtures = read_json((ROOT / "tests/fixtures/verifier.json").read_bytes())
    results = {name: [] for name in ("deterministic", "model", "hybrid")}
    env = ClinicalEnv(Registry(ROOT / "data"))
    for row in fixtures:
        pre, _ = env.reset(0, "c0001")
        action = dict(kind="defer", reason=row["reason"], refs=row["refs"])
        env.step(action)
        item = env.state.history[0]
        vote = row["mock"]
        provider = Mock("[]" if vote == "malformed" else mock_response(vote))
        for _ in range(2):
            for name, submissions in results.items():
                start = perf_counter_ns()
                cause = None
                if name == "deterministic":
                    verdict = mechanical(pre, item).integrity
                elif name == "model":
                    packet = request(pre, action)
                    verdict, cause, _ = assess(packet, invoke(provider, packet))
                else:
                    result = verify(pre, item, provider)
                    verdict, cause = result.hybrid, result.cause
                elapsed = (perf_counter_ns() - start) / 1e6
                submissions.append(
                    Submission(
                        fixture=row["id"],
                        reference=row["expected"],
                        verdict=verdict,
                        latency_ms=elapsed,
                        cost=0.0,
                        error=cause not in (None, "criterion_abstention"),
                    )
                )
    return {k: metrics(v) for k, v in results.items()}


if __name__ == "__main__":
    print(
        json.dumps(
            dict(
                scope="synthetic integrity probes with scripted mock",
                clinical=None,
                real_provider=None,
                results=run(),
            ),
            indent=2,
        )
    )
