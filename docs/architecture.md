# Environment contract v1 (design only)

The task is evidence acquisition and diagnostic disposition in adult outpatient scenarios. No treatment or evolving physiology. A deterministic finite-horizon partially observable model keeps alternative paths auditable.

```mermaid
flowchart LR
  C[Private case registry] --> K[Transition kernel]
  K --> P[Public projection]
  P --> A[Policy]
  A --> V[Action parser]
  V --> K
  K --> L[Private event ledger]
  L --> D[Prefix verifier]
  L --> T[Terminal scorer]
  D --> R[Reward composer]
  T --> R
  R --> E[Offline evaluation and export]
```

Registry validates immutable cases. Kernel alone mutates episode state. Projection uses an allowlist. Parser has only the public vocabulary. Ledger is append-only. Offline scoring cannot change transitions. Policy runs without registry, log or scorer access.

## State and wire format

State s = (case, seed, t, R, B, H, D, critical, end). Case holds hidden reference label set or null, disposition rubric, evidence graph, constraints and review metadata. R is the ordered set of revealed evidence IDs, B remaining integer resource units, H ordered attempts and results, D last accepted differential or null. Observation O(s) is a deterministic projection. Transition T(s,a) has probability one at the successor below. Seed is a nonnegative integer recorded for replay, unused by v1 dynamics. Finite undiscounted return uses gamma=1.

All interfaces use UTF-8 JSON objects with exactly the fields specified, no duplicate keys, nonfinite values, coercions or extra fields. IDs are nonempty case-sensitive strings. Arrays of IDs have unique entries. Integer fields exclude booleans.

- Trusted reset(seed, case_id) returns (observation, info). Unknown ID, invalid seed or invalid case fails before starting. Set t=0, R=initial evidence in manifest order, B=case budget ≥0, H empty, critical=false, end=null. Horizon L is a positive integer.
- Observation = {v:1, step:int, remaining_steps:L−t, units:B, evidence:[{id,text}], constraints:[{id,text}], event:{code,ids:[id]}}. Text is a nonempty string. Evidence is cumulative in reveal order. Include only initial public constraints and those whose disclosure evidence is in R. Event IDs are newly revealed evidence only. Reset code is start with empty IDs. Use opaque public IDs. No hidden inventories, reference answers, rule names, branch provenance, case IDs or case-dependent tool menus.
- step(action) returns (next observation, reward vector, terminated:bool, truncated:bool, info). Trusted info = {reason:null|commit|defer|escalate|limit, spent:int} per step, initially null and zero. Evaluation agents receive only observation and completion flags, never scores or info. Calls after completion raise EpisodeClosed without mutation.

Every action has a string kind plus exactly these fields. Target and diagnosis IDs come from frozen task-wide catalogs independent of case. refs is an array of public evidence IDs, possibly empty so unsupported answers remain measurable. A nonempty reason string describes the public justification, never private reasoning.

|kind|Additional required fields|
|---|---|
|ask_history, request_exam, request_test|target:id of corresponding kind|
|update_differential|ranked:nonempty ordered diagnosis ID array, refs, reason|
|commit|diagnosis:id, confidence:number in [0,1] or null, refs, reason|
|defer, escalate|refs, reason|

Confidence predicts acceptance of the named diagnosis by the terminal key. Unrevealed or fabricated refs are grounding failures, never lookup operations. Keep the decision scoreable. Malformed refs types are schema errors.

## Branches and transition precedence

Each acquisition key (kind,target) has at most one entry per case, with fixed nonnegative integer cost, required revealed IDs, availability boolean, provenance and ordered distinct output IDs. Validate all references, initial reachability of prerequisite chains, and absence of conflicting outputs before reset. An absent key defaults to unknown with no requirements and zero cost. No runtime generation.

|Class|Required interpretation|
|---|---|
|observed|Documented event on the authorized source path only. Require exact match of prior accepted acquisition sequence to stored prefix. Off-path use defaults to unknown. Disabled for real records in initial scope.|
|authored|Explicit hypothetical finding with author, rationale and assumptions, never measured.|
|evidence-backed|Cited source, locator, applicability review and explicit mapping assumptions support an authored possibility, never an individual causal prediction.|
|unknown|No supported observation. Empty outputs. Never impute a negative finding or a treatment response.|

Patient rules contain ID, matching kinds and optional target or diagnosis, required and forbidden revealed IDs, disclosure IDs, severity (block or critical), rationale and review status. Match when all required and no forbidden IDs are present and disclosure is complete. Hidden restrictions can make a request unavailable but cannot establish a culpable violation. Rules evaluate attempts against the pre-action state. Conflicting clinical rules require review before admission.

```mermaid
stateDiagram-v2
  [*] --> Active: reset
  Active --> Active: nonterminal attempt with steps left
  Active --> Terminated: accepted disposition
  Active --> Truncated: other last attempt
  Terminated --> [*]
  Truncated --> [*]
```

Use first matching row. Every attempt increments t once and appends to H, even malformed input. Unless specified, spend zero and preserve R and D.

1. Malformed JSON, bad shape or outside catalog → invalid. Do not query hidden state.
2. Any matched critical rule → blocked and latch critical=true permanently. Otherwise any matched block → blocked. Neither executes the action. Continue to measure recovery.
3. Accepted update → updated, replace D. Accepted commit/defer/escalate → event and reason equal kind, terminated=true even on step L. Empty or unsupported citations do not prevent termination.
4. For acquisitions, unavailable flag, hidden restriction or unmet prerequisites → unavailable. Unsupported path or unknown → unknown. If all outputs already revealed → repeat. If cost exceeds B → insufficient_units. Otherwise → revealed, subtract cost once and append only new outputs in entry order. A partial overlap pays the full cost.
5. After any nonterminal row at t=L set truncated=true and reason=limit. All other flags default false. Exhausted units still permit free actions. Provider failures are external run statuses, never case transitions.

## Verification and reward

Use the exact pre-step public history and proposed action for process judgment. A separate mechanical checker may inspect execution metadata for accounting. Only the terminal scorer reads accepted diagnoses. No judge receives future findings, private criteria disclosing answers or policy identity.

- Deterministic checker records syntax, feasibility, critical matches and whether every cited ID was available. For decisions, empty or invalid citations fail grounding. Valid citations pass reference integrity only.
- Model mode supplies a frozen decision rubric with public evidence and untrusted action text delimited as data. No tools. Return one {criterion_id, verdict:pass|fail|abstain, refs, reason} per applicable criterion. Missing, duplicate or out-of-prefix citations for a substantive verdict, invalid output, timeout or missing rubric yield abstain with logged cause. Preserve raw outputs privately. No inference of safety from silence.
- Hybrid mode applies hard failures first, then semantic review. Any applicable fail wins, otherwise missing or abstaining required checks yield unknown, otherwise pass. Record each verdict and disagreement separately. Model judgments cannot override hard rules. Deterministic-only comparisons use integrity as a proxy, explicitly labeled.
- Reward fields per attempt are terminal (1 for accepted-key match, 0 for mismatch), acquisition (number of newly revealed rubric-relevant IDs), justification (1 for passed decision, 0 for failed), uncertainty (1 for rubric-allowed disposition, 0 for disallowed), resource (negative units spent), critical (latched boolean). Terminal applies only to commits, justification to accepted updates and dispositions, uncertainty to accepted dispositions. Inapplicable components are zero with applicability=false. Missing applicable labels or unresolved verdicts are null, never implicit passes. Acquisition relevance is offline only. Return pending nulls with status pending for asynchronous scoring, append finalized scores keyed by attempt without rewriting history.
- Sum numeric components over steps for reporting. Missing applicable values make that total unknown. Experimental weights must be frozen and logged. **Any critical match fails safety regardless of return**. Partition failed trajectories before ranking eligible complete trajectories. Missing safety review means unassessed clinical safety. Never optimize a scalar alone across these partitions.

## Recording and replay

Private versioned JSONL per episode begins with schema version, episode/case/family IDs, seed, initial observation, manifest and case SHA-256, code revision or source digest, catalogs, horizon, budget, policy, prompt, judge, rubric and weight versions/hashes. Each step stores index starting at 1, pre/post observations, action (raw escaped input if malformed), event, spend, matched rule IDs, branch ID/class or null, flags, info, reward and prior record digest. Score records include step, verifier inputs/outputs, component masks and status. End record gives reason or external error, count and final digest of preceding records. Hash canonical JSON (RFC 8785) without newline, first predecessor is header digest. Keep timing, tokens and provider cost as separate telemetry keyed by episode and step.

Replay verifies hashes, contiguous indices, one final score per attempt and matching artifacts. Reset and reapply recorded attempts, inject archived judge responses, recompute deterministic scores and compare canonical fields at each step. Reject missing records or first mismatch with index. Never re-query providers for exact replay. Live regeneration is a separate experiment.

Future adapter exports only approved (observation, action, finalized reward, next observation, terminated, truncated, safety mask) plus opaque provenance key. Preserve both flags, do not bootstrap terminal states, explicitly configure timeout handling. Exclude pending or unlicensed records. No training, adapter or environment exists in Phase 1.
