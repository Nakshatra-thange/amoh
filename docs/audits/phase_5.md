# Phase 5 audit · 2026-12-16

**Offline engineering PASS. Live evaluation BLOCKED.** No paid inference,
external case transfer, clinical performance claim, hosted CI claim or
Phase 6 work. The starting checkout was clean at c89627e. No dataset or
dependency changes.

## Scope and decisions

- Added `src/clingym/agents/__init__.py` with a provider-neutral request
  interface, explicit public projection, fixed mock, scripted and random
  controls and an OpenAI-compatible HTTPS Chat Completions adapter.
  The adapter requests one JSON object. The environment validates the raw
  action against the discriminated schema and catalog, retaining invalid
  attempts without behavior retries. The frozen public schema is included
  in the prompt. No conversation store, answer keys, episode IDs, costs,
  prior reasoning or policy identifiers enter the model payload.
- Added `src/clingym/evals/{__init__,runner,metrics}.py`,
  `configs/experiments/{offline,live}.json`, `scripts/benchmark.py`,
  `tests/test_benchmark.py`, README instructions and the
  [baseline report](../baseline_report.md). Updated trajectory.py and
  rewards/ledger.py to recognize the earlier audited writer digests while
  continuing to recompute the unchanged source tree and replay each step.
- Schedule seed 1729. Case and repetition determine common action seeds.
  A fresh adapter is constructed per job. The initial arm is uniformly
  inserted before, between or after the interactive and matched arms.
  Interactive must precede matched. The paired controls use their own
  interactive evidence. Controls are diagnostic probes only.
- Static episodes use a one-step overlay on a detached validated case.
  Matched reset uses exactly the ordered revealed IDs and remaining units
  before disposition. Constraints are reprojected and compared by canonical
  hash with the source evidence, constraints and units. Prior actions and
  scores are stripped. An interactive limit or transport timeout uses the
  last observation in a separate source stratum. Other missing sources are
  counted explicitly. Static non-dispositions consume the attempt and
  truncate. Static acquisitions are never compared as efficiency measures.
- A frozen plan binds the configuration, task manifest, package sources,
  schema/prompt, lock and reward file. Each private run checkpoint embeds
  its own finalized JSONL or failure prefix, request hashes and telemetry.
  Model ID, seed and condition live in the enclosing job. The job and
  matched payload are bound by the ledger's experiment view digest.
  Checkpoints are atomically replaced and chained. Resume validates a
  contiguous prefix and restores budget charges. Sealed runs are replayed.
  Recompute verifies prompts, matches, actions, score records and summary
  without inference. Retain independent checksums. Hashes do not sign data.
  Checkpoint granularity is one job. An interruption inside a job can lose
  its in-flight usage, so live recovery would require billing reconciliation.
- Only transport failures are retried with the identical packet. Timeout is
  a socket timeout. The runner reserves maximum tokens and USD before a
  request, uses packet byte length plus 64 as an input size guard and checks
  returned usage. Unknown usage retains the full reservation. Reported
  usage totals exclude unknown calls and show their count separately.
  The byte guard is a planning heuristic, not provider-certified metering.
  Credentials come from OPENAI_API_KEY only in the transport. Exceptions
  are classified without logging bodies or keys. The HTTP test used a
  substituted connection and dummy key. No credential check was needed.
- The v1 runner rejects live plans before transport construction. The
  fixtures grant local validation and editing only. Obtain explicit
  data-use permission, provider selection and budget approval, verify
  credentials and model access, and review the gate before live execution.
  No CLI switch or environment variable overrides this restriction.

## Metrics and limits

Rates pool eligible counts within case, then average cases within family
and families equally. JSON preserves descriptive numerators, denominators,
excluded episode reasons and repeat dispersion. Resource medians and ECE
weight eligible observations equally within case then equalize cases and
families. Ten equal-width confidence bins include 1 in the final bin.
Comparisons retain common eligible pairs, subtract within case and average
by family. The bootstrap draws families 10,000 times with seed 1729,
retaining all repetitions and recomputing pooled ECE. Reported intervals
use nearest-rank 2.5% and 97.5% endpoints. Fewer than two families or
undefined draws yield null. Results are split-specific and exploratory.

Only valid completed or truncated episodes enter behavioral estimates.
Availability and scheduled keyed sensitivity include failures. Critical
coverage requires an explicit critical rule. Provisional readiness and
mechanical process results are separate from clinical measures. There are
no independent annotations, H2 variant pairs or clinician-level estimates.
See [evaluation protocol](../eval_protocol.md) and [data policy](../data_policy.md).

## Actual verification

Local macOS. During development used `.venv/bin/ruff format` on edited
files and `.venv/bin/ruff check --fix .` for imports. A corrupted checkpoint
test exposed a missing-key exception. The reader now verifies the checksum
and schedule before restoring telemetry. Final commands used separate shells.

```sh
uv sync --locked --python 3.11 && uv run --locked ruff check . && uv run --locked ruff format --check . && uv run --locked python -m pytest -q && uv run --locked python scripts/validate_dataset.py && uv build
```

CPython 3.11.14 passed locked installation, lint and formatting (32 files),
245 tests in 2.54 s, validation of 5 cases, sdist and wheel builds.

```sh
export UV_PROJECT_ENVIRONMENT=.venv/py312
uv sync --locked --python 3.12 && uv run --locked ruff check . && uv run --locked ruff format --check . && uv run --locked python -m pytest -q && uv run --locked python scripts/validate_dataset.py && uv build
```

CPython 3.12.11 passed the same checks, 245 tests in 4.97 s. These are
the same tests across interpreters.

```sh
.venv/bin/python scripts/benchmark.py plan && .venv/bin/python scripts/benchmark.py plan --config configs/experiments/live.json && .venv/bin/python scripts/benchmark.py run && shasum -a 256 artifacts/pilot/{results.json,report.md,seal.json} && .venv/py312/bin/python scripts/benchmark.py recompute && shasum -a 256 artifacts/pilot/{results.json,report.md,seal.json} && cat artifacts/pilot/report.md
.venv/bin/python scripts/episode.py replay artifacts/phase3-example.jsonl
.venv/py312/bin/python scripts/score.py replay artifacts/phase4-example.jsonl --sha256 f007c879ced54b2595636b7e10dfc5f56726f65652f9c9c5f003a4f350ac9b3b
shasum -a 256 data/manifests/v1.json
git diff --check
```

The earlier three-step pending and scored defer examples both replayed.
The original Phase 2 manifest remains
`5aaad166187de6e763461c069c9193a5b4150368a47d22716331b7f40801ebf8`.
Diff check passed. For the new offline run, Python 3.12 replay reproduced
Python 3.11 outputs byte for byte. Wall times will vary on a fresh run.

|Private artifact under artifacts/pilot/|SHA-256 before and after recompute|
|---|---|
|results.json|`aef7daaed09fd6347cecf87426b645214273038a530c0f4496d8591bcf9c336b`|
|report.md|`9a30bc2a8259317d0a38e42df06cbcb6f1ae95f3a3a21b60556af3c899821e09`|
|seal.json|`346e6ebdae86cf042b0a9d27298805b11bdea3043d0f8e5e073f5b762dc7307b`|

## Acceptance gate

|Check|Status|Evidence|
|---|---|---|
|Offline reproducibility|PASS|90 finalized records replayed. Both reports hash identically across interpreters.|
|Failure accounting|PASS|78 dispositions and 12 truncations. Tests cover transport retries, behavioral errors, provider and harness failures, missing pairs, cap exhaustion and partial resume.|
|Eligibility and pairing|PASS|30 matching source hashes. Tests cover keyless cases, null confidence, unreviewed labels, critical rules, weighted families, timeout prefixes and undefined intervals.|
|Split isolation|PASS|72 development runs and 18 engineering holdout runs reported separately. No tuning. Live plan excludes the reserved family.|
|Live pilot|BLOCKED|72 planned runs only. Authorization, provider and budget approval missing. No account availability verified.|
