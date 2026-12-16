# Phase 2 audit · 2026-12-16

**PASS for local engineering acceptance.** Five synthetic, provisional adult
outpatient fixtures. No clinical validation or hosted CI result for these edits.

## Changes and decisions

- Added `src/clingym/schemas.py` (strict Pydantic v2 models),
  `src/clingym/validation.py` (admission, public initial projection, family checks),
  `src/clingym/dataset.py` (strict JSON, hashes, split and manifest comparison)
  and `scripts/validate_dataset.py` (read-only CLI with redacted failures).
- Added `data/catalog.json`, `data/cases/c0001.json` through `c0005.json`,
  `data/manifests/v1.json`, [dataset card](../dataset_card.md), this audit
  and `tests/test_dataset.py`. Updated README.md, pyproject.toml, uv.lock,
  tests/test_package.py and .github/workflows/checks.yml.
- Preserved the pending Phase 1 README consolidation, audit and protocol edits.
  No version control history changes. No simulator, scoring or training.
- The static graph checks reject cycles and enumerate feasible evidence subsets
  under prerequisites, disclosed rules, horizon and cost. This is intended for
  small graphs. The v1 admission profile restricts authoring to provisional
  synthetic material and rejects overlapping rule matches for manual review.
  It does not infer medical contradictions from prose.
- All five are development-quality fixtures. The seeded engineering partition
  exercises disjointness without representing an unseen evaluation cohort.
  No experimental tuning. Expansion awaits justified content and review.

## Local verification

macOS, uv 0.9.28, Pydantic 2.14.4, Ruff 0.14.10, pytest 8.4.2.
Ran from the project root in separate shells. During authoring ran
`.venv/bin/ruff format .` and `.venv/bin/ruff check --fix .`.
Final checks used the following commands.

```sh
uv sync --locked --python 3.11 && uv run --locked ruff check . && uv run --locked ruff format --check . && uv run --locked python -m pytest -q && uv run --locked python scripts/validate_dataset.py && uv build
```

Python 3.11.14 passed locked installation, lint, formatting (7 files),
81 tests in 0.15 s, validation of 5 cases, source and wheel builds.

```sh
export UV_PROJECT_ENVIRONMENT=.venv/py312
uv sync --locked --python 3.12 && uv run --locked ruff check . && uv run --locked ruff format --check . && uv run --locked python -m pytest -q && uv run --locked python scripts/validate_dataset.py && uv build
```

Python 3.12.11 passed locked installation, lint, formatting (7 files),
81 tests in 1.71 s, validation of 5 cases, source and wheel builds.
The same suite ran twice. No remote run was triggered or claimed.
`git diff --check` passed. `shasum -a 256 data/manifests/v1.json` returned
`5aaad166187de6e763461c069c9193a5b4150368a47d22716331b7f40801ebf8`.

## Acceptance

|Criterion|Status|Evidence|
|---|---|---|
|Cases validate|PASS|Both CLI runs accepted 5/5. Controlled mutations cover types, missing fields, references, graph cycles, budget, horizon, fact conflicts and rule conflicts.|
|Disjoint and reproducible|PASS|Seed 1729, 4 development families, 1 engineering holdout. Tests cover reordered and repeated families, duplicates, shared sources, overlap, file changes and manifest drift.|
|Alternative provenance|PASS|11 authored branches and 5 explicit unknowns. Tests reject unsupported sources, missing outputs, invented unknown outputs and unsupported costs.|
|Status and limitations visible|PASS|All five provisional with empty reviewer lists, explicit source permissions, case assumptions and dataset card. Unsupported approvals and uses rejected.|
|Defined leakage checks|PASS|Projection invariant to private key changes. Negative tests cover label strings, opaque IDs, canaries, catalog drift, filenames, hidden metadata and manifest extra fields.|
|Automated checks|PASS locally|Both Python targets passed. Workflow now includes dataset validation. Phase 1 hosted CI does not cover these changes.|

## Remaining dependencies

No engineering blocker to Phase 3 fixture work. Independent clinicians and
steward approval remain outstanding. No authorization to publish or train.
Fresh restricted families are necessary for research evaluation. Static
leakage checks do not cover future interactive histories or provider behavior.
Stop at Phase 2.
