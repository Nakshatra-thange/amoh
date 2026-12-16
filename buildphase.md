# ClinGym — Build Phases

## Objective

Build a reproducible clinical reasoning environment, step-level verifier and evaluation harness that exposes differences between terminal diagnostic accuracy and the quality of sequential decisions. Complete each phase's acceptance gate before proceeding. All thresholds below are engineering targets, not measured results or clinical standards.

## Phase 1 — Research and environment specification

**Goal:** Establish a defensible research gap before writing the simulator.

- Read and verify primary sources for MedAgentBench, AgentClinic, MedAlign, HealthBench, MedQA, process reward models, verifiable rewards, calibration and reward hacking. Record versions, licenses, limitations and overlaps with ClinGym.
- Define research hypotheses, adult outpatient scope, exclusions, unit of evaluation and baseline comparisons.
- Specify a partially observable environment: hidden state, observation, action, transition, reward, termination and unknown counterfactual behavior.
- Define the threat model: hidden-label leakage, judge bias, unsupported outcomes, reward gaming and unsafe actions.
- Write architecture decisions, data governance rules and a preliminary evaluation protocol. Initialize Python package, linting, tests and CI.

**Deliverables:** `docs/research.md`, `docs/architecture.md`, `docs/eval_protocol.md`, `docs/data_policy.md`, package skeleton and CI.

**Acceptance gate:** Every hypothesis has a measurable endpoint; the novelty claim is qualified against prior work; the environment contract and exclusions are documented; CI passes.

## Phase 2 — Clinical case and dataset engineering

**Goal:** Create a small, auditable corpus without treating synthetic outcomes as observed facts.

- Define Pydantic schemas for case ID, family ID, provenance, hidden state, initial observation, evidence items, constraints, permissible actions, authored transitions, terminal rubric and review status.
- Create 5 development fixtures first, then target 30–50 cases if quality permits. Include ambiguous cases, missing evidence, contradictory findings and resource constraints.
- Distinguish observed, authored, evidence-backed and unknown branches. Store references and assumptions for each branch. Do not fabricate treatment outcomes.
- Split by case family before tuning; freeze the held-out manifest and hashes. Validate licenses and avoid protected health information.
- Add schema validation, consistency checks, duplicate detection and leakage tests. Seek independent clinician review; label unreviewed cases provisional.

**Deliverables:** `data/cases/`, `data/manifests/`, `src/clingym/schemas.py`, dataset card and validation scripts.

**Acceptance gate:** All cases validate; no family overlap across splits; every alternative branch has provenance or an explicit unknown marker; review status is visible.

## Phase 3 — Interactive clinical environment

**Goal:** Implement a deterministic, replayable environment with partial observability.

- Implement `reset(seed, case_id)` and `step(action)` with observation, reward, terminated, truncated and info outputs. Add a Gymnasium adapter for structured actions.
- Implement typed actions: ask history, request examination, request test, update differential, commit diagnosis, defer/escalate.
- Track revealed evidence, available resources, action history, constraints, step budget and terminal state. Keep hidden answers outside agent observations and tool schemas.
- Implement authored state transitions, invalid-action handling, repeated-action behavior, resource accounting and explicit unknown outcomes.
- Record versioned JSONL trajectories and support deterministic replay. Add scripted oracle and random policies for debugging only.

**Deliverables:** `src/clingym/env/`, `src/clingym/actions.py`, `src/clingym/trajectory.py`, replay CLI and unit/integration tests.

**Acceptance gate:** Identical seeded actions replay identically; hidden labels never enter observations; invalid actions and unsupported branches behave as specified; all fixtures pass.

## Phase 4 — Clinical verifiers and reward engine

**Goal:** Evaluate observable decisions independently of terminal correctness.

- Implement deterministic schema, feasibility, evidence-reference and explicit safety-constraint checks.
- Implement rubric-grounded model judge with structured outputs, cited evidence IDs, abstention and versioned prompts. Judge only information available at the decision point.
- Build hybrid verification and keep verifier judgments distinct from reference labels. Create positive, negative and ambiguous decision fixtures.
- Implement a configurable reward vector: terminal correctness, evidence acquisition, justified decisions, uncertainty and resource costs. Prevent repeated evidence collection from farming rewards.
- Track critical violations separately with a non-compensatory failure criterion. Record reward decomposition and judge disagreements.
- Evaluate verifier precision/recall, false acceptance, false rejection, agreement, abstention, consistency, cost and latency against independent annotations where available.

**Deliverables:** `src/clingym/verifiers/`, `src/clingym/rewards/`, `configs/rewards.yaml`, verifier test corpus and validation report.

**Acceptance gate:** Mechanical constraints pass deterministic tests; critical failures cannot be hidden by terminal rewards; judge failures are explicit; clinical validity claims are withheld without expert review.

## Phase 5 — Agent integration and benchmark harness

**Goal:** Compare model behavior under controlled, reproducible conditions.

- Implement provider-neutral model adapters with structured tool calls, timeouts, bounded retries, token accounting and secret handling.
- Build static vignette, interactive agent and scripted baseline policies. Document information-access differences; include a matched-information comparison where possible.
- Freeze prompts, budgets, model versions, case splits and run configurations. Target three available models and multiple repetitions within a predefined cost budget.
- Record actions, observations, verifier outputs, termination reason, latency and cost. Separate provider failures from clinical-policy failures.
- Compute terminal accuracy, critical violation rate, unsupported decisions, premature commitment, appropriate deferral, resource use and calibration when confidence labels are meaningful.
- Report paired case-level comparisons and bootstrap intervals when sample size permits; avoid treating repeated runs as independent cases.

**Deliverables:** `src/clingym/agents/`, `src/clingym/evals/`, `configs/experiments/`, benchmark CLI, raw trajectories and baseline report.

**Acceptance gate:** One command reproduces local evaluation from stored trajectories; all failures are accounted for; held-out results are separate from development tuning.

## Phase 6 — Counterfactual research, robustness and RL readiness

**Goal:** Investigate whether the environment and reward signals measure the intended behavior.

- Create paired case variants changing one supported factor at a time: evidence availability, allergy constraint, resource availability or contradictory finding. Revalidate each variant; do not infer causal patient outcomes.
- Measure decision changes, hypothesis revision, uncertainty and appropriate deferral. Distinguish sensitivity to relevant factors from instability under irrelevant changes.
- Compare terminal-only versus process-aware rewards; ablate individual reward components and verifier types.
- Red-team repeated actions, premature termination, unsupported evidence references, judge prompt injection and overconfident guesses. Quantify reward exploits and document fixes.
- Export trajectories with observation/action/reward/termination fields and provenance. Validate the Gymnasium adapter with a toy policy and demonstrate reward optimization on synthetic fixtures if feasible.
- Optional: run a small post-training experiment only if compute, licensing and reward quality permit; compare held-out behavior, not just training reward. No claim of clinical improvement without expert evidence.

**Deliverables:** `experiments/counterfactuals/`, `experiments/ablations/`, `experiments/reward_hacking/`, RL export adapter and research results.

**Acceptance gate:** Paired variants have documented assumptions; reward exploits and negative results are reported; held-out evaluation is preserved; RL readiness is demonstrated without requiring expensive training.

## Phase 7 — Research publication and reproducibility

**Goal:** Deliver a credible research artifact that another engineer can inspect and reproduce.

- Build a lightweight dashboard for side-by-side trajectories, revealed evidence, verifier disagreements, reward breakdown and aggregate metrics. Clearly label synthetic and unreviewed cases.
- Write a technical report covering related work, methodology, dataset, environment, verifier design, experiments, limitations, negative results and future work.
- Publish a dataset card, environment card, evaluation protocol, pinned dependencies, example configurations and reproducibility commands.
- Audit logs and repository for secrets, private information and hidden-answer leakage. Verify redistribution permissions before publishing cases.
- Record a short demo showing two alternative paths through a case and how terminal correctness can differ from process quality. Use actual measured outputs, not fabricated metrics.
- Prepare a concise founder outreach note describing the contribution, findings and unresolved research questions.

**Deliverables:** `README.md`, `docs/report.md`, `docs/reproducibility.md`, `web/`, demo, tagged release and final audit.

**Acceptance gate:** A clean checkout runs the offline demo and tests; every reported number traces to a versioned experiment; limitations and review status are prominent; no clinical deployment claims.

## Proposed repository layout

```text
clingym/
  README.md
  buildphase.md
  pyproject.toml
  docs/
  configs/
  data/cases/
  data/manifests/
  src/clingym/
    env/
    verifiers/
    rewards/
    agents/
    evals/
  experiments/
  tests/
  scripts/
  web/
  artifacts/
```

## Working rules for the coding agent

Work on one phase at a time. Inspect existing files before modifying them. Prefer small tested modules over premature services. Never invent clinical references, labels, outcomes or benchmark results. Never use real patient records without appropriate authorization and governance. Keep secrets out of source control. Record assumptions and blockers, run tests, and write a phase audit listing completed work, commands, actual results and remaining limitations. Stop at each acceptance gate for review.
