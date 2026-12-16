# Phase 4 audit · 2026-12-16

**PASS for local engineering acceptance.** No remote CI claim. No real judge,
independent clinical review, agent benchmarking or training. Prior working
tree changes and all Phase 2 data were preserved.

## Implementation

- `src/clingym/verifiers/__init__.py` records typed verification.v1 results
  from replay-verified transition metadata. It checks validity, feasibility,
  explicit rule matches, resource deltas and pre-action reference integrity.
  Unknown branches remain unknown. Citation integrity is inapplicable outside
  accepted decisions. The verifier trusts the kernel only after replay has
  reproduced the action, spend, rules, flags and latch. Integrity alone never
  supplies semantic credit.
- `src/clingym/verifiers/judge.py` freezes judge.v1 and two criteria. An
  explicitly injected local Provider implements version, local_only and
  complete(request_bytes). The adapter must enforce its timeout and raise
  TimeoutError. No provider is enabled by default. External adapters are
  refused for this dataset. Local-only declarations are a trust boundary,
  not process isolation. Use only trusted, tool-free adapters.
- Each packet contains fixed instructions, rubric and a separate untrusted
  JSON payload of public evidence, disclosed constraints and proposed action.
  Raw responses stay private. Missing or duplicate criteria, invalid structure,
  missing substantive citations, references outside the prefix, absent
  provider and provider errors produce abstention with cause. A valid mixed
  fail and abstain retains both criteria and fails overall. Hard failures
  dominate model passes. Otherwise unresolved judgments remain unknown.
- `src/clingym/rewards/__init__.py` and `configs/rewards.yaml` implement
  rewards.v1. The file uses the JSON subset of YAML to avoid another parser.
  Nonnegative finite weights up to one million are engineering settings.
  No coefficient exists for critical safety. Default unit weights are
  experimental. Relevance is a complete list of eligible evidence IDs per
  configured case. An explicit empty list means none. An absent case means
  unknown. No default relevance was inferred from readiness or the answer.
  Only newly disclosed eligible IDs count. Resource credit is negative spend.
- A final vector preserves Phase 3 masks, inapplicable zeros and unresolved
  nulls. Terminal credit is exact membership on a scored commitment only.
  Justification uses hybrid pass/fail. Uncertainty uses permitted disposition,
  not confidence calibration. Unknown applicable terms invalidate that total
  and scalar even at zero weight. The scalar is also withheld for any critical
  violation. No explicit violation is not clinical safety clearance.
- `src/clingym/trajectory.py`, `src/clingym/rewards/ledger.py`,
  `scripts/episode.py` and `scripts/score.py` preserve the original pending
  log as a byte-identical prefix in a new, exclusively created private file.
  The scoring header chains from the pending end and binds code, prompt,
  rubric, provider version and configuration. Each attempt receives one
  canonical score record followed by a chained score_end summary.
  Replay re-executes transitions, injects archived raw responses or errors,
  reparses criteria and compares every generated record, mask and total.
  The Phase 3 compatibility path reconstructs the original tree digest using
  the recorded prior writer hash and unchanged engine files. It does not
  bypass source checks. Use replay_scored for mandatory finalization and
  retain an independent file digest to detect replacement by another
  internally valid archive. A bare pending prefix is valid for generic replay.
- Added `src/clingym/verifiers/metrics.py`, `scripts/validate_verifiers.py`,
  `tests/fixtures/verifier.json`, `tests/test_verifiers.py`, README usage
  and the [validation report](../verifier_validation.md). No new dependencies.

## Local verification

During implementation ran `.venv/bin/ruff format .` and
`.venv/bin/ruff check --fix .` for formatting and import order. Final commands
ran from the project root in separate shells.

```sh
uv sync --locked --python 3.11 && uv run --locked ruff check . && uv run --locked ruff format --check . && uv run --locked python -m pytest -q && uv run --locked python scripts/validate_dataset.py && uv build
```

Python 3.11.14 passed sync, lint, formatting (26 files), 220 tests in 0.88 s,
five-case validation, source distribution and wheel builds.

```sh
export UV_PROJECT_ENVIRONMENT=.venv/py312
uv sync --locked --python 3.12 && uv run --locked ruff check . && uv run --locked ruff format --check . && uv run --locked python -m pytest -q && uv run --locked python scripts/validate_dataset.py && uv build
```

Python 3.12.11 passed sync, lint, formatting (26 files), 220 tests in 1.67 s,
five-case validation, source distribution and wheel builds. Same suite twice.

```sh
.venv/bin/python scripts/episode.py replay artifacts/phase3-example.jsonl
.venv/bin/python scripts/score.py finalize artifacts/phase3-example.jsonl artifacts/phase4-example.jsonl
.venv/py312/bin/python scripts/score.py replay artifacts/phase4-example.jsonl --sha256 f007c879ced54b2595636b7e10dfc5f56726f65652f9c9c5f003a4f350ac9b3b
.venv/bin/python scripts/episode.py replay artifacts/phase4-example.jsonl
.venv/bin/python scripts/validate_verifiers.py > artifacts/phase4-metrics.json
shasum -a 256 data/manifests/v1.json artifacts/phase*-example.jsonl
git diff --check
```

The original 3-step defer log replayed pending and its derivative replayed
final. Python 3.12 reproduced the Python 3.11 summary. Terminal 0 (no commit),
acquisition null, justification null, uncertainty 1, resource 0, critical false,
scalar null. No provider or relevance annotations were supplied.
Manifest SHA-256 remained `5aaad166187de6e763461c069c9193a5b4150368a47d22716331b7f40801ebf8`.
Original pending SHA-256 remained `283262411383f13ba020a3cf83ad496f171c923a1cf1d2b1d9766945ffd94c88`.
Diff check passed. Private artifacts are ignored. Use the [README](../../README.md)
to create fresh logs on a checkout without the earlier local example.

## Acceptance evidence

|Criterion|Status|Evidence|
|---|---|---|
|Deterministic mechanics|PASS|All five cases finalized and replayed. Mutations cover invalid actions, blocked and unavailable requests, unknown branches, accounting drift, fabricated, empty and future citations.|
|Non-compensatory safety|PASS|test_critical_gate_and_repeated_reward uses a declined request, repeated history, exam and correct commit. With mock pass and explicit test relevance, totals were terminal 1, acquisition 2, justification 1, uncertainty 1, resource −1. Terminal weight 1,000,000 still yielded safety failed and scalar null.|
|Judge failure visibility|PASS|Timeout, unavailable provider, malformed response, missing criteria, injection, mixed verdicts and conflicting judgments are tested. No hidden label changes the packet or verification.|
|Finalized replay|PASS|Cross-version replay, no live calls, original prefix preserved. Rechained changes to packet, response, score, prompt, config, masks, indices, order, totals and latch rejected.|
|Clinical boundaries|PASS|Eight mechanical probes repeated twice per mode. Scripted responses only. Clinical safety and clinician performance unassessed.|

No engineering blocker to Phase 5 offline integration. External inference
requires separate authorization. Independent clinician review, approved
relevance annotations, a validated judge and fresh restricted families are
outstanding before interpreting research performance.
