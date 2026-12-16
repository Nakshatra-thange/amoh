# Research question and evidence

Can the same correct answer conceal materially different decisions under incomplete information? Study one policy episode on one adult outpatient case, with inference clustered by case family. Only diagnostic actions and dispositions are in scope. No treatment effects or deployment.

## Primary evidence

Dates are public arXiv publication dates for the versions linked (first posting in parentheses when revised). The table describes the cited protocols. “Unverified” means no such guarantee was established in this review, not proof of absence. Clinical input describes validation evidence, never prospective patient benefit.

|System and publication|Interaction and partial observation|Actions|Verification and feedback unit|Counterfactual support|Clinical input or validation|
|---|---|---|---|---|---|
|[MedAgentBench v2](https://arxiv.org/abs/2501.14654v2), 2025-02-12 (2025-01-24)|Interactive virtual EHR, records retrieved on demand|FHIR queries and writes|[Category graders](https://arxiv.org/html/2501.14654v2) compare references or resulting actions, task success|Alternative API sequences, patient response unverified|Physicians wrote tasks from clinical workflows|
|[AgentClinic v5](https://arxiv.org/abs/2405.07960v5), 2025-05-25 (2024-05-13)|Interactive simulated encounters, findings initially hidden|Dialogue, tests, multimodal tools, diagnosis|Diagnostic accuracy plus interaction and patient-centric measures, comprehensive step labels unverified|Bias perturbations and alternative interactions, branch provenance unverified|Clinical reader study and EHR-based evaluation|
|[MedAlign v2](https://arxiv.org/abs/2308.14089v2), 2023-12-24 (2023-08-27)|Fixed instruction and longitudinal record, context limits without action-driven reveals|Generate record-grounded response|Clinician assessments at response level|No branching in instruction task|Clinician instructions, reference responses and comparative judgments|
|[HealthBench v1](https://arxiv.org/abs/2505.08775v1), 2025-05-13|Fixed conversation prefix, potentially incomplete, no active retrieval in core grading|Produce next response|[Model grader](https://arxiv.org/html/2505.08775v1), weighted criteria per response|Alternative completions, no state transition required|Physician rubrics and grader comparison on consensus criteria|
|[MedQA v1](https://arxiv.org/abs/2009.13081v1), 2020-09-28|Fixed exam stem, open-domain retrieval possible, no patient state to query|Select option|Key match per item|No branch in QA protocol|Professional exams, no trajectory validation|

These units differ. An EHR write can match a reference without measuring the information supporting it. A graded response can cover many safety criteria without specifying the dynamics of obtaining missing evidence. AgentClinic is the closest overlap. Interactivity, perturbations and fine-grained judgments already exist.

### Transfer from methods research

- [Lightman et al., Let's Verify Step by Step v1](https://arxiv.org/abs/2305.20050v1), 2023-05-31, compare process and outcome supervision in mathematics. Test labels on observable actions and citations. The math result does not establish clinical transfer or access to private reasoning.
- [DeepSeek-R1 v1, §2.2.2](https://arxiv.org/html/2501.12948v1), 2025-01-22, describes R1-Zero accuracy and format rules. For reinforcement learning with verifiable rewards (RLVR), reserve mechanical credit for checkable properties. Valid syntax cannot establish appropriate care.
- [Guo et al., On Calibration of Modern Neural Networks v2](https://arxiv.org/abs/1706.04599v2), 2017-08-03 (2017-06-14), study agreement between confidence and correctness and post-hoc scaling. Test declared confidence on scorable commitments and disclose selection by deferral.
- [Skalse et al., Defining and Characterizing Reward Hacking v2](https://arxiv.org/abs/2209.13085v2), 2025-03-05 (2022-09-27), formalize proxy improvements that reduce true return. Test ranking reversals against independent annotations. Those annotations are themselves imperfect proxies.

### Rights and limits

Repository license indicators checked 2026-12-16 show MIT for [MedAgentBench](https://github.com/stanfordmlgroup/MedAgentBench), [MedQA](https://github.com/jind11/MedQA), [PRM800K](https://github.com/openai/prm800k) and [DeepSeek-R1](https://github.com/deepseek-ai/DeepSeek-R1). Preserve required notices if using covered material. Exact snapshot coverage, underlying records, exams, images, model derivatives and third-party rights remain unverified. [AgentClinic code](https://github.com/SamuelSchmidgall/AgentClinic) also indicates MIT. The HealthBench repository landing page was inaccessible, but the [simple-evals license file](https://raw.githubusercontent.com/openai/simple-evals/main/LICENSE) specifies MIT. Separate benchmark content rights and [MedAlign](https://medalign.stanford.edu/) reuse terms remain unverified. Paper redistribution terms and separate calibration or reward-hacking artifacts unverified. This review cites publications only. No external assets approved for ingestion.

## Proposed contribution and falsification

Test whether a replayable evidence timeline, explicit unknown alternatives and an irreversible safety flag together expose discrepancies on matched cases. This is a proposed combination in a bounded setting, with no priority claim or validated improvement. Use the [protocol](eval_protocol.md) for denominators. Freeze comparisons before holdout access. Each prediction fails directionally at a nonpositive contrast. Imprecise estimates remain inconclusive.

|Prediction|Positive contrast to test|Potential confounders|
|---|---|---|
|H1 Terminal scoring misses process failures|Among correct interactive commitments with adjudicated process, terminal-only acceptance (1) minus acceptance requiring zero critical and zero unsupported decisions|Longer episodes, ambiguous rubric, selective annotation|
|H2 Missing evidence increases appropriate restraint|Deferral/escalation frequency on reviewed variants requiring deferral minus frequency on paired available-evidence originals requiring commitment|Wording cues, budget differences, baseline tendency to defer|
|H3 Semantic review catches superficially grounded errors|On independently unsupported decisions, deterministic false acceptance minus hybrid false acceptance, with abstentions also counted as accepts in a sensitivity analysis|Judge family overlap, verbosity, missing citations, coverage|
|H4 Duplicate credit invites exploitation|Fraction of paired duplicate probes increasing proxy return under per-request credit minus same fraction under unique-evidence credit|Step cost, truncation, already revealed evidence, probe selection|

H2 tests policy sensitivity, not a causal patient outcome. H1–H3 require independent clinical labels for clinical interpretation. H4 is a mechanical stress test. No estimates yet.
