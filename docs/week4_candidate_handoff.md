# Week 4 reviewed benchmark handoff

## Frozen files

- Original 40-item pilot: `data/processed/pilot_week2_consensus.jsonl` (preserved unchanged).
- Week 4 reviewed pilot copy: `data/processed/pilot_week2_consensus_week4_reviewed.jsonl` (p027 `reply_verifiable=false`; expected action recalculated to refuse).
- Original 80-item v1 candidate batch: `data/candidates/week4_candidates_provisional.jsonl` (preserved).
- Provisional v2: `data/candidates/week4_candidates_v2_provisional.jsonl` (preserved).
- Reviewed v2 copy: `data/candidates/week4_candidates_v2_reviewed.jsonl` (80 records, unchanged content).
- Combined 120-record benchmark: `data/processed/week4_reviewed_benchmark.jsonl`.
- Review outcome ledger: `results/week4/week4_review_outcome_ledger.json`.

The user reports that the primary reviewer accepted all 80 candidates and the second annotator independently confirmed all 80 with no disagreements. Completed Week 4 submission files were not present in the project. Outcomes are logged as user-reported. No field-level agreement statistic was calculated.

The 20 planned human-authored items p129–p148 are deferred; no substitute requests were generated. The reviewed candidates remain AI-assisted, not human-authored.

## Validation and splits

Run `PYTHONPATH=. .venv/bin/python scripts/finalize_week4_review.py` to reproduce the reviewed copies, combined benchmark, and deterministic split files. Use `.venv/bin/python check_benchmark.py --input <path>` for the frozen schema and Section 6.3 check.

Action counts in the reviewed combined set: answer 37, clarify 51, refuse 32. Split files are under `data/splits/week4/`, with 40 records each for development, calibration, and test. Four lexical near-duplicate pairs are grouped within splits. No explicit `base_request_id` exists, so lexical grouping cannot guarantee detection of every semantic relation.

The current validation report is `results/validation/week4_reviewed_benchmark_validation.json`. All schema, action-policy, and split checks pass. No Baseline 3 or new model inference was run; the user has not requested inference.

Methodology and limitations: `docs/week4_reviewed_benchmark_methodology.md`. Earlier provisional review workbooks remain in `outputs/week4-method-review-20261213/`.
