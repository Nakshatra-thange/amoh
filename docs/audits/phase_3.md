# Phase 3 audit · 2026-12-16

**PASS for local engineering acceptance.** Five provisional synthetic adult
outpatient fixtures. No clinical validation, treatment simulation, training,
semantic scoring or hosted CI claim. Earlier uncommitted work remains in place.

## Contracts and boundaries

- `src/clingym/env/registry.py` loads the validated manifest, catalog and
  cases as a byte snapshot. It returns detached models. Construct a fresh
  registry to check files on disk. The CLI does this each invocation.
  From the repository root use `ClinicalEnv()` from `clingym.env`, or supply
  `Registry(path_to_data)` explicitly. The wheel contains code only.
- `env/__init__.py`, `state.py`, `kernel.py` and `projection.py` separate the
  trusted API, episode data, transitions and public allowlist. Reset takes
  (seed, case_id) and returns (observation, info). Step returns (observation,
  vector, terminated, truncated, info). State snapshots and vectors are private.
  Disclosure is derived from ordered cumulative evidence. The old Phase 2
  inspection helper exposed rule IDs. It now shares the live projection,
  assigning p001 onward in disclosure order with case order breaking ties.
  No case, catalog, split or version changed.
- `actions.py` accepts strict native dictionaries or UTF-8 JSON objects.
  Only catalog IDs for diagnoses and targets are accepted. Distinct nonempty
  string refs survive even if fabricated. Invalid attempts consume one step.
  `policies.py` contains a fixed history probe and a seeded random baseline.
  Neither receives a case, ledger, reward or trusted info. There is no
  privileged oracle. Python object boundaries are not a security sandbox.
- `env/gym.py` exposes `ClinGym(case_id="c0001")` as a Gymnasium Env. Its
  custom spaces take the same structured action dicts and return the same
  variable-length observation dicts without tokenization or numeric encoding.
  Target and diagnosis IDs map directly through the shared catalog. Sampled
  actions use the space RNG. Observation samples are structural examples.
  Reset returns (observation, {}). Step preserves both flags, supplies empty
  info and constant 0.0 solely for Gymnasium compatibility. No private reward
  is exposed. No vectorization, learner compatibility or useful RL signal
  is claimed.
- Added Gymnasium and rfc8785 to pyproject.toml and uv.lock. Updated the
  package description in src/clingym/__init__.py, README and the dataset
  card's historical simulator wording. Tests are in tests/test_environment.py.

## Private recording and replay

`src/clingym/trajectory.py` seals a completed episode to a new path. The
`clingym.pending.v1` JSONL profile stores a deterministic header ID for the
same configuration, decimal seed string (avoids JSON integer precision loss),
source-tree, catalog, manifest, rubric and case digests, initial observation
and versioned policy metadata. Unused prompt, judge and weights are null.
The full file digest distinguishes different trajectories under one header.
Each step carries the previous RFC 8785 canonical record SHA-256 without
newline, contiguous index, pre/post observations, attempt, event code and IDs,
rule and branch metadata, spend, flags, info and reward masks. Invalid wire
bytes are hex encoded. Invalid native objects use a tagged diagnostic encoding.
The end binds the last step, count and reason. Incomplete episodes cannot seal.

Offline replay regenerates each record from archived actions and compares
canonical bytes in order, including the end. Recomputed chains alone cannot
make a false transition pass. A complete valid substitute history could be
rehashed, so retain the independent file SHA-256 for identity verification.
There is no signing or crash recovery. Keep private logs under ignored
artifacts/ with access restricted. Exact replay requires matching source files.

Only resource debit and latched critical state are resolved immediately.
Inapplicable dimensions are zero with false masks. Applicable unresolved
dimensions are null and status is pending. Replay checks those placeholders.
Final score records, one-score-per-attempt validation, verifier inputs,
archived judge outputs and score recomputation await Phase 4.

## Verification

Commands below ran from the project root in separate shells. During development
`.venv/bin/ruff format .` and `.venv/bin/ruff check --fix .` formatted code
and sorted imports. An initial adversarial test found that serializing a
malformed native tuple turned it into a valid list. Tagging invalid native
inputs before replay fixed the mismatch. A native Decimal coercion probe
also led to an explicit confidence type check. Both are regression tested.

```sh
uv sync --locked --python 3.11 && uv run --locked ruff check . && uv run --locked ruff format --check . && uv run --locked python -m pytest -q && uv run --locked python scripts/validate_dataset.py && uv build
```

Python 3.11.14 passed locked sync, Ruff lint and formatting (18 files),
156 tests in 0.56 s, validation of 5 cases, sdist and wheel builds.

```sh
export UV_PROJECT_ENVIRONMENT=.venv/py312
uv sync --locked --python 3.12 && uv run --locked ruff check . && uv run --locked ruff format --check . && uv run --locked python -m pytest -q && uv run --locked python scripts/validate_dataset.py && uv build
```

Python 3.12.11 passed locked sync, Ruff lint and formatting (18 files),
156 tests in 7.81 s, validation of 5 cases, sdist and wheel builds.
Same suite on both targets. Gymnasium 1.4.0 and rfc8785 0.1.4.

```sh
shasum -a 256 data/manifests/v1.json
.venv/bin/python scripts/episode.py run artifacts/phase3-example.jsonl --case c0001 --seed 7
.venv/bin/python scripts/episode.py replay artifacts/phase3-example.jsonl
.venv/py312/bin/python scripts/episode.py replay artifacts/phase3-example.jsonl --sha256 283262411383f13ba020a3cf83ad496f171c923a1cf1d2b1d9766945ffd94c88
git diff --check
```

Manifest SHA-256 remained `5aaad166187de6e763461c069c9193a5b4150368a47d22716331b7f40801ebf8`
as recorded in [Phase 2](phase_2.md). Diff check passed. Actual CLI output follows.

```text
sha256=283262411383f13ba020a3cf83ad496f171c923a1cf1d2b1d9766945ffd94c88
run OK steps=3 reason=defer scoring=pending
replay OK steps=3 reason=defer scoring=pending
replay OK steps=3 reason=defer scoring=pending
```

## Acceptance evidence

|Criterion|Status|Evidence|
|---|---|---|
|Deterministic replay|PASS|Byte-identical repeated recordings for each policy on each case, cross-version example, rejection of artifact drift, malformed chains, omissions, reordered steps and rehashed false transitions.|
|Transitions|PASS|All seven kinds, invalid attempts, blocked and latched rules, delayed disclosure, unavailable prerequisites, unknown explicit and absent branches, repeated and partially overlapping evidence, insufficient units, updates, final-step dispositions, truncation and closed-state isolation.|
|Public/private separation|PASS|Identical observation histories after changing only private key and rationale in a temporary revalidated copy. Tests cover future evidence, private rule IDs, detached outputs, unsupported refs and neutral adapter outputs.|
|All fixtures|PASS|Both debug policies and Gymnasium check_env with rendering skipped on each of five cases. Mutations stayed in temporary copies. The split remains engineering-only.|

No engineering blocker to Phase 4. A new registry profile would be required
for observed or evidence-backed paths, which Phase 2 excludes. No patient
outcome inference or clinical interpretation is authorized. Independent
review and release governance remain outstanding.
