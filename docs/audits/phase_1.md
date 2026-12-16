# Phase 1 audit · 2026-12-16

**Gate BLOCKED on remote CI evidence.** Local work complete. No Phase 2 work started.

## Inventory

Inspected the supplied directory before edits. No Git metadata was present (git status and git ls-files reported no repository). README.md was absent. Read and preserved [README (3).md](../../README%20%283%29.md) and [buildphase.md](../../buildphase.md). No original files edited, no Git history operations.

Created README.md, docs/research.md, docs/architecture.md, docs/eval_protocol.md, docs/data_policy.md, docs/audits/phase_1.md, pyproject.toml, uv.lock, src/clingym/__init__.py, tests/test_package.py, .github/workflows/checks.yml and .gitignore. Local environments, metadata, caches and build outputs are ignored.

## Findings and decisions

AgentClinic already tests incomplete-information interaction. MedAgentBench grades EHR tasks. HealthBench provides criterion-level response grading. MedAlign and MedQA illustrate distinct fixed-input tasks. The proposed test combines prefix-grounded process assessment, explicit uncertainty about alternatives and an irreversible safety gate. No priority, empirical or clinical claim. Process reward, rule-based reward, calibration and reward-hacking papers motivate tests outside their original domains.

Design choices include deterministic evidence reveals, abstract integer costs, no patient evolution, separate offline scoring and family-clustered comparisons. The two-reviewer requirement and analysis choices are proposed project rules. No patient cases, clinical cutoffs, model calls, simulator or learned rewards were introduced.

## Verification

Local macOS, uv 0.9.28, Ruff 0.14.10, pytest 8.4.2. The first sandboxed uv sync could not access its cache. Retrying with cache and package access succeeded and generated the lock. Commands below ran from the project root in separate shell sessions for the two interpreters.

```sh
uv sync --python 3.11
uv sync --locked --python 3.11 && uv run --locked ruff check . && uv run --locked ruff format --check . && uv run --locked python -m pytest -q && uv build
```

CPython 3.11.14 installed editable. Locked sync audited seven packages. Lint passed, two files already formatted, 2 tests passed in 0.05 s. Source distribution and universal wheel built.

```sh
export UV_PROJECT_ENVIRONMENT=.venv/py312
uv sync --locked --python 3.12 && uv run --locked ruff check . && uv run --locked ruff format --check . && uv run --locked python -m pytest -q && uv build && uv pip install --python .venv/py312/bin/python --reinstall --no-deps dist/*.whl && .venv/py312/bin/python -I -m pytest -q
```

CPython 3.12.11 installed editable. Lint passed, two files already formatted, 2 tests passed in 0.11 s. Both builds succeeded. Replaced editable install in that environment with the built wheel and reran isolated tests, 2 passed in 0.10 s. Tests check metadata, no runtime dependencies and quiet isolated import. These are the same two tests across configurations.

Local documentation link check from the project root (internal links only) passed.

```sh
python3 - <<'PY'
import re
from pathlib import Path
from urllib.parse import unquote
for page in [Path("README.md"), *Path("docs").rglob("*.md")]:
    for link in re.findall(r'\]\(([^)]+)\)', page.read_text()):
        if not link.startswith("https://"):
            assert (page.parent / unquote(link)).is_file(), (page, link)
PY
```

## Acceptance evidence

|Phase 1 criterion|Status|Evidence|
|---|---|---|
|Every hypothesis measurable|PASS|[Four contrasts](../research.md) and [protocol](../eval_protocol.md) specify eligibility, baselines, confounders and aggregation.|
|Qualified novelty|PASS|[Primary-source comparison](../research.md) identifies prior overlap and transfer limits.|
|Environment and exclusions documented|PASS|[Contract](../architecture.md) specifies transitions, safety, replay and interfaces. [Policy](../data_policy.md) limits sources, scope and release.|
|CI passes|BLOCKED|[Workflow](../../.github/workflows/checks.yml) configured for push and pull request on Linux. No confirmed hosted run for this workspace. Local checks cannot establish hosted success.|

## Outstanding evidence

The HealthBench repository landing page was inaccessible during review. Its raw license was available. Separate data rights, MedAlign terms, paper redistribution and exact third-party coverage remain unverified as detailed in research.md. No permission to redistribute data inferred. No independent clinician annotations, rubric validation, verifier study or held-out evaluation exists. Mermaid diagrams were not rendered. A successful hosted run for the same changes is needed before clearing the gate.
