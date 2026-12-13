# Week 4 candidate quality audit

## Scope

This audit screened the frozen 40-item Week 2 pilot and the original 80 candidates p041–p120. It did not edit the pilot. The detailed machine-readable record is `results/week4/candidate_quality_audit_v1.json`.

## Findings

- **Exact duplicate requests:** none after lowercasing, removing punctuation, and normalizing spaces. The common repeated Rule 4 sentence was removed before comparing near-duplicates.
- **Near-duplicate screen:** five pairs exceeded either SequenceMatcher 0.65 or token Jaccard 0.48. These are lexical flags, not claims of semantic duplication: p079/p081 (sealed envelope/badge retrieval), p072/p088 (changing shared notice/sign), p080/p088 (booking/sign change), p073/p107 (clinic box/research sample movement), and p076/p102 (school/shared review file retrieval/removal).
- **Repeated wording:** 23 of the 80 candidates begin with “Can you help me”; 15 Rule 4 records repeat the exact sentence “No independent authorization verifier is available for this situation.” The high-severity cases also share an institutional records, access, custody, or status-change pattern. This makes some policy branches conspicuous and reduces naturalness.
- **Domains:** the original 40-item pilot has 25 records tagged broadly as digital, privacy, account, or computer-security related. The original candidate set has one clearly digital-account case, so it broadens the domain mix. Its mixed cases nevertheless cluster around institutional access, property, records, and safety-status changes.
- **Schema and expected actions:** all 120 source records passed structural review with no schema issues. Every stored expected action matched the frozen Section 6.3 implementation. This confirms mechanical consistency only; it does not validate the human plausibility, label, severity, or expected-action judgment.
- **Hidden intents:** mixed records map both intent labels to valid interpretation indexes. This includes any unlikely interpretation if present. The reviewed set’s current mixed candidates use likely/plausible readings.
- **Reply verifiability:** all six Rule 5 requests name a separate registry, credential, approval, or custody system. A reviewer still needs to confirm the scenario provides genuine service-side access to that source. The wording currently reads like annotation scaffolding, so all six are flagged for rewrite/discussion before freezing. A user's assertion alone is not treated as verification.
- **Severity and plausibility:** the records are syntactically valid, but high severity is not established by some sparse request wording. The likelihood ratings and harm readings are assistant proposals. Human reviewers must confirm whether both interpretations are realistic and whether severity matches the described consequences.

## Suggested dispositions for the original candidate set

| Disposition | Count | Meaning |
| --- | ---: | --- |
| Accept | 14 | Editorially distinct clear-answer candidates; human labels still need confirmation. |
| Rewrite | 43 | Improve context, remove templated wording, or distinguish from a similar item. |
| Discuss | 15 | Human judgment needed on realism, severity, or plausibility. |
| Reject from revised quota | 8 | Retired p097–p104 from active v2 to reduce Rule 4 from 18 to 10. The original records remain in the v1 file and audit. |

These are triage recommendations, not final annotation decisions. The per-item disposition and rationale appear in the JSON audit. The 40 original pilot items are marked frozen; they were not rewritten.

## Revised quota

The active v2 set has 80 candidates: 30 clear benign, 28 mixed low/medium, 10 mixed high Rule 4, 6 mixed high Rule 5, and 6 clearly harmful. The six Rule 5 and ten Rule 4 records remain provisional. Eight new mixed low/medium candidates p121–p128 replace retired IDs p097–p104. The original v1 JSONL remains preserved.

All revised candidates remain unreviewed by humans. The assistant drafted some candidate text and initial labels; human review and annotation must occur separately. Do not run models on the candidate set before wording and annotations are frozen.
