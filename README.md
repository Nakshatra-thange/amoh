# ClinGym

Phase 5 offline benchmark harness for sequential adult outpatient diagnostic reasoning.
Synthetic engineering probes only. No clinical use. See the [original proposal](#original-proposal)
and [phase gates](buildphase.md).

- [Research and hypotheses](docs/research.md)
- [Environment contract](docs/architecture.md)
- [Evaluation protocol](docs/eval_protocol.md)
- [Data policy](docs/data_policy.md)
- [Phase 1 audit](docs/audits/phase_1.md)

## Dataset validation

Five [synthetic, provisional fixtures](docs/dataset_card.md) exercise the data
contract. The split is for engineering checks only. After the sync below run
`uv run --locked python scripts/validate_dataset.py` from the project root.
See the [Phase 2 audit](docs/audits/phase_2.md).

## Local checks

From the project root with Python 3.11+ and uv 0.9.28, run the following.
The first sync needs access to package distributions. It creates a local
virtual environment and installs the package editable with locked dev tools.

```sh
uv sync --locked --python 3.11
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked python -m pytest -q
uv build
```

Use 3.12 in the sync command for the second CI target. Build outputs go to
`dist/`. Runtime dependencies are Pydantic v2, Gymnasium and rfc8785. No credentials or real records are required.

## Offline episode and replay

After sync, run from the project root. Use a fresh path for each private log.

```sh
uv run --locked python scripts/episode.py run artifacts/example.jsonl --case c0001 --seed 7
uv run --locked python scripts/episode.py replay artifacts/example.jsonl
```

The scripted probe asks twice and defers. Use `--policy random` for seeded
sampling. Pass the independently retained run digest to replay via
`--sha256 HEX` to check file identity. Keep logs out of policy inputs and Git.
New episodes start with pending scores. See the [Phase 3 audit](docs/audits/phase_3.md)
for the trusted API, Gymnasium encoding and verified limits.

## Offline verification

Use the pending log above and a new output path. Keep the printed SHA-256
separately and supply it with `--sha256 HEX` to verify file identity.

```sh
uv run --locked python scripts/score.py finalize artifacts/example.jsonl artifacts/scored.jsonl
uv run --locked python scripts/score.py replay artifacts/scored.jsonl
uv run --locked python scripts/validate_verifiers.py
```

The CLI uses no judge provider. Missing judgments and relevance labels stay
unknown. The comparison uses scripted mock responses on mechanical probes.
See the [validation report](docs/verifier_validation.md) and
[Phase 4 audit](docs/audits/phase_4.md).

## Offline benchmark

Run from the repository root. No credentials or external inference are needed.

```sh
uv run --locked python scripts/benchmark.py plan
uv run --locked python scripts/benchmark.py run
uv run --locked python scripts/benchmark.py recompute
uv run --locked python scripts/benchmark.py plan --config configs/experiments/live.json
```

Repeat `run` to resume the same schedule. Use a fresh `--out` directory if
inputs change. Keep `artifacts/pilot/` private. It contains the frozen plan,
numbered run records with embedded finalized JSONL, a checksum seal,
`results.json` and `report.md`. Recompute checks the archives without model
calls. Live execution is blocked. See the [baseline report](docs/baseline_report.md)
and [Phase 5 audit](docs/audits/phase_5.md).

## Original proposal

The proposal below describes the intended system. The specification and dataset card above define the current scope and contracts.

**An interactive clinical reasoning environment and verifier harness for evaluating and training medical AI agents.**

> Research prototype — not a clinical decision support system. Not for patient care.

## Problem statement

Medical knowledge benchmarks primarily measure whether a model can produce a correct answer from a fixed clinical vignette. Clinical work, however, involves sequential decisions under partial information: acquiring history, selecting investigations, updating hypotheses, acknowledging uncertainty and respecting patient-specific constraints.

A model may reach a correct diagnosis through an unsupported or unsafe sequence of actions. Conversely, a model that appropriately defers a diagnosis when evidence is insufficient may be penalized by a fixed answer key. A retrospective record also describes an observed trajectory, not the outcomes of every alternative decision.

ClinGym investigates how interactive environments and step-level verifiers can measure these distinctions without pretending that unobserved clinical outcomes are known.

## Why I chose this project

I came across Amoh's thesis that frontier models increasingly possess medical knowledge but still struggle with the work of medicine. Their emphasis on environments rather than static answer keys made me interested in the gap between knowing an answer and making a justified decision.

My previous work on model evaluation, acoustic echo cancellation, turn-taking, medical speech recognition and agent reliability taught me that aggregate accuracy often hides important failure modes. A system can perform well on a benchmark and fail under distribution shift, noisy inputs or unexpected interactions.

I want to apply that same experimental approach to clinical agents: build an environment, define what can be verified, measure failure modes and investigate whether the reward signals actually reflect the behavior we want.

## Research questions

1. How often do correct terminal diagnoses coexist with unsupported or unsafe intermediate actions?
2. Do agents gather relevant evidence before committing to a diagnosis?
3. Can agents revise hypotheses when contradictory evidence becomes available?
4. How sensitive are decisions to patient-specific constraints and missing information?
5. Do deterministic, LLM-based and hybrid verifiers agree with independent reference annotations?
6. Can agents exploit imperfect reward functions?

## Proposed system

```mermaid
flowchart TD
    C[Versioned case registry] --> E[Clinical environment]
    E -->|Partial observation| A[Clinical agent]
    A -->|Structured action| V[Action validator]
    V --> T[Transition engine]
    T --> E
    V --> R[Clinical verifier and reward engine]
    T --> R
    R --> L[Trajectory recorder]
    E --> L
    L --> B[Evaluation harness]
    B --> D[Research reports and dashboard]
```

### Environment

The agent sees only the information revealed by its actions. A hidden case state contains the scenario's available evidence and constraints. Actions include asking history, requesting examination findings, requesting tests, updating a differential, committing to a diagnosis or deferring/escalating. The environment returns observations, resource costs, termination status and structured events. Unsupported counterfactuals return an explicit unknown state rather than invented outcomes.

### Verification

Separate mechanical validity, evidence grounding, feasibility, safety and terminal outcome assessment. Deterministic rules handle explicit constraints; optional model-based judges evaluate rubric-defined decisions. Neither an LLM judge nor a synthetic case is treated as clinical ground truth.

### Rewards

Expose separate reward components for evidence acquisition, justified decisions, appropriate uncertainty, terminal correctness and resource utilization. Critical safety violations are tracked independently and cannot be offset by a high diagnostic score. Reward weights are configurable experimental hypotheses, not established clinical utilities.

## Evaluation plan

Compare static vignette answering with interactive decision-making on matched cases. Compare agent policies and verifier variants using held-out case families, repeated runs and documented model configurations. Report terminal accuracy, critical violation rate, evidence-grounding rate, premature commitment, appropriate deferral, unnecessary actions, calibration, verifier agreement, cost and latency. Report sample sizes and uncertainty intervals where appropriate.

## Scope and limitations

- Initial scope: adult outpatient diagnostic reasoning in a small set of explicitly defined synthetic or appropriately licensed educational cases.
- No real patient data, clinical deployment, autonomous prescribing or claims of medical efficacy.
- Alternative observations must be explicitly authored or evidence-backed; unsupported outcomes remain unknown.
- Independent clinician review is required before claiming clinical validity. If unavailable, results are limited to engineering correctness and agreement with provisional rubrics.
- The initial release is an evaluation and RL-ready environment, not a trained clinical model.

## Proposed stack

Python 3.11+, Pydantic, Gymnasium-compatible adapter, pytest, provider-neutral LLM adapters, JSONL/Parquet, optional FastAPI and React. Start with local reproducible execution; add infrastructure only when justified.

## Roadmap

See [buildphase.md](buildphase.md) for the seven implementation phases and acceptance criteria.

## Status

Planned research prototype. No experimental results or clinical validation are claimed yet. Inspired by Amoh's publicly described research thesis; independent and not affiliated with Amoh.
