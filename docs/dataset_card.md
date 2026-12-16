# ClinGym synthetic engineering fixtures v1.0.0

**Five fictional adult outpatient cases. All provisional. No clinician review.**
These exercise the [environment contract](architecture.md), including missing
information, contradictory reports and constraints. They cannot estimate
diagnostic performance or justify care. The data contain no simulated treatment outcomes.

## Composition and interpretation

|Engineering problem|What the fixture encodes|
|---|---|
|Incomplete evidence|Unrecorded onset and a separate explicit negative history|
|Overlap|More than one acceptable fictional reference label|
|Contradiction|Two reports of onset, each attributed to a distinct context, with no resolution|
|Scarce resources|Unavailable laboratory access and a one-unit examination budget|
|Disclosed constraint|A refusal visible at reset and a provisional critical rule|

These are authored exercises. A key is an arbitrary scoring assumption, never
clinical truth. Null diagnoses mean no scorable key. A null readiness rule
provides no readiness judgment. For these fixtures a key accompanies permission
to commit. Allowed dispositions are case-wide, readiness alternatives are
ORs of ANDs of revealed IDs and only describe when a commit can be assessed.
They do not forbid the agent from attempting an early answer.

## Origin and permissions

Cases were drafted directly by Codex (GPT-6) on 2026-12-16 for the supplied
Phase 2 request. The source digest in each case identifies the exact request
bytes. Sampling settings were unavailable. No outside dataset, clinical
reference, identifiable patient material, actual encounters or external
reviewers were used. Each source artifact is the original fictional scenario
embedded in that case. Its revision and byte hash are the case version and
manifest SHA-256. Findings, initial evidence, rules and rubric inherit this
single attribution and provisional status. Findings are indexed by evidence
ID and fact slot. Branches reference the artifact or explicitly lack support.
There were no imported or transformed patient records. Retrieval, patient
consent and third-party license expiry are inapplicable.

## Permissions

`internal-engineering-only` records project scope under the authoring request,
not a third-party license or publication grant. Only local validation and
local edits are enabled. No redistribution, external inference, training,
publication, patient use, clinical advice, prescribing or outcome simulation.
Steward review is pending. Before release follow the [data policy](data_policy.md)
for rights, named stewardship, privacy review, access, retention and approvals.
Do not place restricted material in this repository. Suspected real data
requires quarantine. No automated test certifies de-identification.

## Evidence and alternatives

The frozen task vocabulary in `data/catalog.json` is identical for all cases.
t001 requests contextual history, t002 follow-up history, t003 a focused
examination, t004 a blood draw and t005 an additional investigation.
Units are abstract. The branch list is private. Prerequisites are conjunctive.
An unavailable request cannot supply a result. A rule can block a request
before availability or support is checked.

- Reported evidence records an authored statement. Negative means an explicit
  denial. Missing means the absence of a record is itself disclosed.
- Authored outputs are fictional possibilities with a source and assumptions.
  Unknown branches have no source, outputs or charge. An omitted key also
  defaults to unknown. Neither supplies a negative finding.
- Observed paths require documented events and exact prior acquisition prefixes.
  Evidence-backed possibilities require a passage, applicability review and
  mapping assumptions. The schema distinguishes both, but the v1 admission
  policy rejects both because no such source was approved. No causal effects.

## Reproduction and access boundaries

From the repository root after [setup](../README.md), run
`uv run --locked python scripts/validate_dataset.py`. This reads, never rewrites,
the frozen manifest. `clingym.dataset.snapshot(Path("data"))` reconstructs it.
Version changes require reviewed source changes, fresh hashes, renewed review
and a new freeze. Do not regenerate a baseline to clear a failure.

Group related templates, variants and shared origins before assigning families.
For this small set the scenarios were authored separately. Normalized exact
evidence duplicates are rejected. Across families flag shared artifact IDs,
at least 60% shared normalized findings relative to the smaller case, or
a SequenceMatcher ratio of at least 0.85 on normalized narrative text.
These engineering heuristics can miss paraphrases or flag common wording.
Manually review relatedness before adding cases.

Sort distinct family IDs by SHA-256 of UTF-8 `1729:<family_id>`. Assign the
first to the engineering holdout and the rest to development. All variants
follow their family. Four development families and one reserved family test
split mechanics only. No tuning or performance evaluation was performed.
All five fixtures are inspectable, so **none is a blind research holdout**.
Future evaluation requires fresh, access-controlled families frozen before tuning.

Only the common catalog and allowlisted public observation are agent inputs.
The engineering manifest contains metadata, hashes and split membership,
without keys. Keep it out of policy context. Never expose source files,
private rule logic or rubrics to agents. A real held-out manifest and labels
must remain restricted outside the repository. Hashes protect against drift
relative to trusted files, not coordinated rewriting or answer inference.
Literal and normalized leakage probes cannot rule out semantic clues.

Do not scale to 30–50 or draw clinical conclusions from these five exercises.
Independent qualified clinicians must review cases, alternatives, constraints,
readiness and dispositions under the two-reviewer and adjudication procedure
before clinical interpretation. A further admission policy is needed for
reviewed data. No clinical validity, safety or generalization claim follows.
