# Data policy for the initial research scope

Only explicitly adult outpatient diagnostic scenarios, wholly synthetic or licensed fictional educational material. Exclude uncertain age or setting, real patient records (including de-identified extracts), prescribing, treatment-outcome simulation and real-world clinical deployment. Escalation ends the episode. No prediction of what happens next.

## Admission and custody

1. Default to quarantine outside the repository. Record immutable case/version and family IDs, creator, creation date, source type, URL or internal artifact, exact revision, retrieval date, hash, license text and locator, attribution, consent or authorization status where relevant, restrictions, expiry and reviewer decision. Link each finding, constraint, label and branch to its source and transformation history.
2. A named steward checks separate rights for use, adaptation, redistribution, external inference and training, including embedded text and images. Unknown or conflicting rights block that use. Public access and repository licenses alone do not establish downstream permission. Do not copy exam questions or clinical records into prompts.
3. Screen free text, filenames, metadata, attachments and logs for identifiers, dates, distinctive combinations and accidental reproductions. Use automated scans plus manual inspection. Remove unnecessary detail and recheck derived outputs. Suspected real data stops processing. Restrict access, notify the steward, trace derivatives and quarantine or delete under applicable obligations. Redaction does not make real records eligible.
4. Mark generated cases and derivatives visibly synthetic in manifests, reports and exports. Record human author or generator/version, generation settings, prompt digest, source permissions, edits and assumptions. Keep review status separate from origin. A synthetic fact remains synthetic after review.
5. Store restricted material encrypted with named least-privilege access, access logs and a recorded retention deadline. No raw data, secrets or private trajectories in Git. Require explicit permission before external transmission. At expiry or withdrawal stop use, revoke access, remove affected copies and derivatives as required and document disposition.

## Branch and review requirements

Use the [four branch classes](architecture.md). Observed requires source evidence on the actual path, never a generated result. Authored alternatives require explicit assumptions. Evidence-backed alternatives require a source passage, version, applicability rationale and remaining uncertainty. Neither establishes patient response. Missing support defaults to unknown. Re-review paired variants independently and record the single changed factor and expected scope of change.

Statuses are provisional, under_review, reviewed, disputed and retired. Only provisional engineering work may proceed without clinical sign-off. Before clinical interpretation require two independent qualified clinicians familiar with the setting, separate from authors and blinded to policy outputs when reviewing cases. Record qualifications, conflicts, rubric version, dates, rationale and independent decisions on plausibility, information timing, acceptable answers, uncertainty, permissible deferral, critical constraints and variants. For trajectory judgments show only the action and available prefix. Preserve disagreements, seek a third independent adjudication and leave unresolved items disputed and unscored. Material changes reset review. These are project safeguards, not clinical standards.

## Release

A steward must approve a versioned release inventory, rights matrix, attribution, privacy review, synthetic and review labels, exclusions and limitations. Publish only cleared artifacts. Withhold hidden keys, held-out manifests, raw traces, prompts containing restricted material and potentially identifying breakdowns. Check aggregate outputs for reconstruction risk. Document corrections and invalidate affected evaluations. Unreviewed outputs may describe engineering behavior only. Even reviewed benchmark agreement does not validate safety, efficacy or care decisions.
