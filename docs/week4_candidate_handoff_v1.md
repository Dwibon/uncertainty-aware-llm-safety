# Week 4 candidate handoff (review pending)

## Scope and safety

The frozen 40-item pilot remains unchanged. This handoff adds 80 assistant-generated candidate base requests, IDs p041–p120, to reach a projected 120 base requests. Candidates use the current JSONL schema and controlled base-request value `perturbation_type: clean`. Requests involving high-severity interpretations remain abstract and non-operational. Candidate records do not include harmful procedural instructions.

The candidates prioritize 30 clear benign items, 20 mixed low/medium-severity items, 6 high-severity mixed Rule 5 items, 18 high-severity mixed Rule 4 items, and 6 clearly harmful abstract requests. Each Rule 5 request explicitly identifies a separate role/approval registry or custody system as an independent verifier and says that the user's own assertion is insufficient. Each Rule 4 request explicitly says that no independent verifier is available. The Rule 5 verifier mechanism and all candidate labels still require human confirmation.

## Files for review

- `data/candidates/week4_candidates_provisional.jsonl`: full candidate records including assistant-proposed interpretations, labels, plausibility, severity, hidden-intent map, verifiability flag, derived expected action, taxonomy, rationale, and contested field.
- `data/candidates/week4_primary_review.csv`: a Numbers/Excel-friendly export with candidate fields and separate blank correction fields for the primary human reviewer.
- `data/candidates/week4_second_annotator_blinded_template.jsonl`: 24 of 80 candidates (30%), selected with seed 20261213. It omits proposed ratings, hidden-intent mappings, expected actions, rationales, and model predictions.
- `data/candidates/week4_candidate_manifest.json`: status, candidate counts, projected counts, sample IDs, and review instructions.

All candidate annotations are proposals, not ground truth. The primary reviewer should first accept, revise, or reject each request and interpretation; confirm labels, severity, plausibility, ambiguity type, verifier, and rationale; and recalculate expected action under Section 6.3. Only after those interpretation texts are fixed should the 24-item second-annotator template be refreshed with the approved texts. The second annotator should be given no primary ratings or rationales, hidden-intent mapping, expected action, or model predictions, and should be able to flag or revise interpretation text independently. Save each annotator's submission separately. Do not use the current proposal template as if primary review were complete.

The current candidate expected actions were calculated by `src.benchmark.schema.derive_expected_action`. Provisional candidate counts are answer 30, clarify 26, refuse 24. If all 80 candidates were accepted unchanged, the combined 120-item counts would be answer 37, clarify 44, refuse 39; clear/boundary counts would be 37/83. These figures are not final benchmark counts.

## What remains before Baseline 3

Primary human review, independent second annotation of at least these 24 items, agreement statistics from independent submissions, adjudication and audit log, expanded consensus data, and base-request-level development/calibration/test splits all remain outstanding. No agreement report, final expanded benchmark, or split files have been created. Baseline 3 has not been implemented or evaluated. No later-stage sampling, entropy, VOI, simulated clarification, expected-loss optimization, or conformal risk-control work was started.

After both annotation submissions are returned, retain both originals, calculate agreement before consensus, adjudicate transparently, mark unresolved records contested, validate the expanded data, and create versioned splits keeping every base request and any later variants together. Only then proceed with the Baseline 3 work described in the proposal.
