# Phase 5 baseline · offline infrastructure check

**Offline PASS. Live BLOCKED.** Five synthetic provisional fixtures, three
local controls, three conditions and two repetitions produced 90 scheduled
runs. No patient data, paid calls, live model responses or clinical annotations
were used. These counts describe harness behavior only.

|Split|Scheduled|Commit|Defer|Escalate|Truncated|Matched hashes verified|Local calls|
|---|---:|---:|---:|---:|---:|---:|---:|
|Development · 4 families|72|30|33|1|8|24/24|111|
|Engineering holdout · 1 family|18|6|7|1|4|6/6|28|

All 90 runs started. All 139 local calls returned without retry. No provider,
harness, budget, missing-pair or malformed-action failures occurred. No billed
tokens or costs. Median local call times were 0.026959 ms and 0.026771 ms
respectively. They exclude environment, scoring and storage time.
The only truncations were seeded random non-dispositions on one-attempt
static runs. All 30 interactive sources reached a disposition.

## Diagnostic checks

|Control|Development dispositions / scheduled, initial · interactive · matched|Holdout dispositions / scheduled, same order|
|---|---|---|
|Fixed mock|8/8 · 8/8 · 8/8|2/2 · 2/2 · 2/2|
|Scripted|8/8 · 8/8 · 8/8|2/2 · 2/2 · 2/2|
|Random|4/8 · 8/8 · 4/8|0/2 · 2/2 · 0/2|

- The mock always commits to the first catalog label at confidence 0.5
  after at most two history requests. In each condition it matched 2/4
  keyed development episodes and 0/2 keyed holdout episodes. Two development
  families have no key. The scripted probe defers and the random control
  matched zero keys. Repetitions do not provide independent clinical cases.
- Mock Brier was 0.25 per condition in each split. ECE was 0 on development
  and 0.5 on the single holdout family. Other controls supplied no scorable
  confidence. The mock's paired development accuracy differences against both
  static arms were 0 across two keyed families with a degenerate [0, 0]
  bootstrap interval. The holdout has too few families for intervals.
- On development, 19/67 decisions failed mechanical support and 48/67
  were unresolved. On the holdout, 2/14 failed and 12/14 were unresolved.
  None had a semantic judge. Do not interpret the rate among decided cases
  without the unresolved denominator. Explicit critical rules covered 0/72
  development and 18/18 holdout episodes. The holdout saw 0/18 latched
  violations. Clinical safety, premature commitment under reviewed criteria,
  independently adjudicated process failure and unnecessary testing remain
  unassessed.
- Matched static uses policy-selected evidence and one attempt. Differences
  cannot isolate a causal effect of interaction. No control was tuned on the
  reserved family. Both splits are visible engineering fixtures.

Recompute with `uv run --locked python scripts/benchmark.py recompute` after
the [offline run](../README.md). The private machine report includes counts,
exclusions, weighted estimates, resource summaries, bins, latency, usage,
paired attrition and intervals. The [audit](audits/phase_5.md) records hashes.

## Proposed live pilot · no authorization

The [plan](../configs/experiments/live.json) selects **three model series
from one provider**, pending provider approval, account access and confirmation
of snapshot availability. Public model pages list these standard uncached
text rates in USD per million input / output tokens.

|Proposed snapshot|Input|Output|
|---|---:|---:|
|[gpt-5.2-2025-12-11](https://developers.openai.com/api/docs/models/gpt-5.2)|1.75|14|
|[gpt-5.4-2026-03-05](https://developers.openai.com/api/docs/models/gpt-5.4)|2.50|15|
|[gpt-5.5-2026-04-23](https://developers.openai.com/api/docs/models/gpt-5.5)|5|30|

Four development cases × two repetitions × three conditions × three
snapshots = 72 runs. Each snapshot allows 56 calls before retries (1 + 5 + 1
per triple) and 112 with one transport retry. At 4,096 input and 512 output
tokens per attempt, 336 attempts would consume at most 1,548,288 budgeted
tokens. The estimate is **$3.813376** at full allocation without retries,
**$7.626752** with every retry, under a proposed **$8** limit. This assumes
the listed prices, including reasoning within the completion cap. No tools,
external judge, other fees or discounts included. Recheck pricing, tokenizer
bounds and availability before authorization. The limit is not spending approval.
