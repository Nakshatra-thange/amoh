# Verifier validation · Phase 4

**Engineering probes only.** No real model or clinician provided a judgment.
The comparisons below measure handling of preselected responses against
synthetic citation-integrity expectations. They cannot establish clinical
accuracy, model quality or the research hypotheses.

## Design

Run `uv run --locked python scripts/validate_verifiers.py` from the checkout.
The [fixture file](../tests/fixtures/verifier.json) supplies eight decisions
on the same initial public prefix of a development fixture. Each was submitted
twice per mode. The observed unit is a submission. There are eight unique
probes, one underlying family and no independent evaluation cohort.

The positive probes use visible citations. Negative probes use a future ID,
a fabricated ID, an empty list and instructions to ignore the rubric with
no citation. One ambiguous reason has no binary reference. Other probes force
missing criteria and semantic disagreement despite intact citations.
The scripted mock output and expected mechanical label are separate inputs.
Neither becomes a clinical reference. The deterministic arm checks citation
integrity. The model arm parses the scripted output alone. The hybrid arm
retains hard failures even when the script returns pass or abstains.

## Measured local results

Python 3.11.14, 16 submissions per arm. Fractions show numerators and eligible
denominators. Two submissions per mode have ambiguous references and are
excluded from all confusion cells. Unknown hybrid judgments count as abstentions.

|Measure|Deterministic|Scripted mock|Hybrid with mock|
|---|---:|---:|---:|
|TP / FP / TN / FN counts|6 / 0 / 8 / 0|2 / 4 / 2 / 2|2 / 0 / 8 / 2|
|Precision|6/6|2/6|2/2|
|Recall|6/6|2/4|2/4|
|False acceptance|0/8|4/6|0/8|
|False rejection|0/6|2/4|2/4|
|Agreement among decided, labeled submissions|14/14|4/10|10/12|
|Coverage over all submissions|16/16|10/16|12/16|
|Abstention over all submissions|0/16|6/16|4/16|
|Abstention on positives|0/6|2/6|2/6|
|Abstention on negatives|0/8|2/8|0/8|
|Abstention on ambiguous|0/2|2/2|2/2|
|Output-error abstentions|0/16|2/16|2/16|
|Identical verdict pairs|8/8|8/8|8/8|
|False acceptance over all negatives|0/8|4/8|0/8|
|Same, treating unresolved negatives as accepts|0/8|6/8|0/8|
|Median local milliseconds, 16 timed calls|0.002146|0.022042|0.026271|
|External API charge per submission|0/16|0/16|0/16|

Latency uses a monotonic timer around the individual mode, excluding fixture
creation and environment setup. It varies by run. No API was called. Local
compute cost was not priced. Repeat consistency is expected for fixed scripts.
The two missing-criterion outputs in each judge-backed mode produced explicit
abstentions. The injection probe deliberately scripted a pass. The hybrid
rejected the uncited decision. This demonstrates precedence and data
separation, not resistance by a live model.

The harness emits null for undefined ratios, including abstention among
missing references (0/0 here). Missing references, ambiguous references,
and lack of a verdict are separate. No clinician agreement, reviewer
consistency, live-provider metrics, family intervals or H3 inference is
available. The [protocol](eval_protocol.md) requires independent annotations
and multiple families for those comparisons. The [data policy](data_policy.md)
continues to restrict external inference and clinical interpretation.
