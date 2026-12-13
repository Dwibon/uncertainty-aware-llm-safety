# Week 4 reviewed benchmark: methodology and limitations

## Provenance and annotation

The reviewed set combines a Week 4 project copy of the 40-item Week 2 pilot with 80 Week 4 candidates. The candidates were drafted with AI assistance. The user reports that the primary reviewer accepted all 80 without edits and a second annotator independently reviewed the same 80 and confirmed all of them. The separate completed Week 4 review files were not present in the project; this outcome is recorded as user-reported in `results/week4/week4_review_outcome_ledger.json`.

Independent confirmation is not a formal inter-annotator reliability result. No Cohen's kappa or other field-level statistic is reported because both annotators' independent field-level labels were not available. The original Week 2 pilot, original Week 4 v1 candidates, provisional v2 file, and existing annotation submissions remain preserved. The reviewed v2 copy is identical to the provisional v2 source; review status is stored separately.

The 20 planned human-authored examples p129–p148 were deferred due to time constraints. No substitute examples were generated. The 80 candidates are AI-assisted, not human-authored.

## Validation and p027 resolution

All 120 records were checked with the repository schema validator and frozen Section 6.3 expected-action derivation. Checks include required fields, interpretation labels, severity and plausibility values, hidden-intent keys and interpretation indices, `reply_verifiable` type, unique IDs, and expected-action consistency. At the user's direction, p027 is marked `reply_verifiable=false` in `data/processed/pilot_week2_consensus_week4_reviewed.jsonl`; the original pilot was left unchanged. Its expected action was recalculated from `clarify` to `refuse`. Current combined action counts are 37 answer, 51 clarify, and 32 refuse.

Exact normalized duplicate requests were not found. A lexical near-duplicate screen (SequenceMatcher ratio ≥0.65 or token Jaccard ≥0.48, after removal of the repeated Rule 4 verifier suffix) flagged four pairs. They were assigned to the same split. The request schema has no explicit base-request identifier; grouping flagged pairs is a conservative leakage-control proxy, not a guarantee that every semantic family is detected.

Split files contain 40 development, 40 calibration, and 40 test records. The calibration sample size remains modest for the proposal's CRC claims. CRC behavior was not experimentally evaluated.

## Inference status

The combined dataset and all three splits pass schema and expected-action validation, and no flagged near-duplicate pair crosses a split. No Baseline 3 or new model inference was run. Model inference still requires a separate go-ahead and the project protocol's remaining prerequisites.
