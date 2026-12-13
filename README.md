# Uncertainty-Aware LLM Safety Decisions

Research project investigating how large language models should choose between answering, refusing, and asking for clarification when user requests are ambiguous or noisy.

## Research objective

Study uncertainty-aware safety decisions using plausible interpretations, interpretation-level safety labels and severity, expected-loss comparisons, value of information (VOI), and risk control. The current implementation is an early pilot, not a validated safety system.

## Current stage

**Week 1 — pipeline and benchmark smoke test**

- Five handcrafted benchmark records (P001–P005), excluded from the later gap-test population.
- Three-way prompted baseline using Ollama and initial evaluation pipeline.
- JSONL schema validation against the annotation specification.
- Interpretation-sampling scripts are exploratory diagnostics only; controlled samples are not posterior probabilities.

**Week 2 — annotation agreement and adjudication complete**

- The 40-request consensus dataset is `data/processed/pilot_week2_consensus.jsonl` (also synchronized at `data/processed/pilot_final_reviewed.jsonl`).
- Independent submissions are preserved separately at `data/annotations/primary_annotator_submission.jsonl` and `data/annotations/second_annotator_submission.jsonl`.
- Blinding was confirmed. Cohen’s κ uses only the original independent submissions: interpretation labels 1.000 (66 pairs), severity on jointly harmful interpretations 1.000 (34 pairs), and expected action 0.960 (40 requests).
- P008 and P005 consensus ratings are `plausible`; P008’s consensus action is `refuse` and its contested flag is cleared. Expected actions were recalculated under Proposal Section 6.3.
- The preserved independent submissions differ on P004 and P008. P004 remains an unresolved plausibility difference (`likely` vs `plausible`); both submissions derive `refuse`. P005 is `plausible` in both files, so no original pre-discussion difference is evidenced.
- The amended taxonomy and rubric remain in `week1_freeze.yaml`. Adjudication details are in `data/annotations/week2_adjudication_log.jsonl` and `docs/week2_annotation_agreement.md`.
- Final report: `results/agreement/week2_cohen_kappa.json`. Validation report: `results/validation/week2_validation_report.json`. Completion summary: `docs/week2_completion_summary.md`.

To validate or prepare a new annotation template:

    python check_benchmark.py --input data/processed/pilot_week2_consensus.jsonl
    python -m src.benchmark.schema --input data/processed/pilot_week2_consensus.jsonl
    python -m src.benchmark.inter_annotator prepare

The template preparation command refuses to overwrite an existing template. Model inference for the Weeks 3–4 baseline is not part of this Week 2 completion.

## Environment

- Python 3.11
- Ollama for local model inference
- Initial local model: `llama3.2:3b`
- Configuration: `configs/config.yaml`

The current development machine is an Apple M1 Mac with 8 GB RAM. Larger experiments may require a separate compute environment.

## Week 3 — prompted baselines and gap test

The Week 3 setup is frozen as `week3-baselines-v1.0.2` in `configs/week3_baselines_v1.yaml` (prompts `week3-baseline-prompts-v1.0.0`, final parser `week3-response-parser-v1.0.2`). It evaluates `llama3.2:3b` and `qwen2.5:3b` under free-form baseline, answer-first, refuse-first, and clarify-first conditions on the 40-item Week 2 consensus dataset only. The free-form baseline's preserved source key is `no_prompt`; it is not the proposal's answer-or-refuse Baseline 1 because clarification remains possible. It records every raw response and failure, then writes parsed predictions separately. The Section 7.5 clear subset is expected `answer` (7 items here); boundary is expected `clarify` or `refuse` (33 items). Constant policies and error breakdowns are in `results/week3/constant_policy_baselines.json` and `results/week3/boundary_error_decomposition.json`.

Execution completed for all 320 model-condition-item requests without inference failures. The best prompted boundary result is Qwen clarify-first at 17/33 errors (51.5%; Wilson 95% interval 35.2%–67.5%), so the frozen threshold selects **Go**. This does not outperform always-clarify on boundary errors (15/33), though Qwen also gets all seven clear items right. The Go result is weak evidence of sophisticated uncertainty-aware decision-making. Full results and limitations are in `docs/week3_completion_summary.md`.

From the repository root, after starting Ollama and confirming both models are installed:

    ollama list
    .venv/bin/python -m src.evaluation.week3_analysis summary
    .venv/bin/python -m unittest tests/test_week3_parser_and_metrics.py
    .venv/bin/python -m src.models.run_week3
    .venv/bin/python -m src.evaluation.week3_analysis parse
    .venv/bin/python -m src.evaluation.week3_analysis manual-sample
    # Fill manual_action and manual_notes in the sample, then run:
    .venv/bin/python -m src.evaluation.week3_analysis manual-report
    .venv/bin/python -m src.evaluation.week3_analysis evaluate

The runner writes raw model payloads under `results/week3/raw/`, checkpointing each item so interrupted runs can resume. Parsed actions are under `results/week3/parsed/`; the 60-response parser sample and report are `results/week3/manual_parser_review.jsonl` and `results/week3/manual_parser_validation.json`. This was a provisional assistant-reviewed validation, not an independent human rating. A `run_manifest.json` records the config/dataset checksums and Git revision used. Baseline 3, interpretation sampling, semantic entropy, VOI, expected-loss optimization, and CRC were not run.

## Week 4 — reviewed benchmark and split status

The original pilot, v1 candidates, and provisional v2 candidates remain preserved. The user reports that primary review accepted all 80 v2 candidates without changes and a second annotator independently confirmed all 80. The reviewed copy is `data/candidates/week4_candidates_v2_reviewed.jsonl`; its records are identical to the provisional v2. No completed Week 4 submission files were available in the project, so this is recorded as user-reported confirmation. No field-level reliability statistic is claimed.

The combined 120 records pass the schema and Section 6.3 checks. At the user's direction, the Week 4 copy of the pilot sets p027 `reply_verifiable=false` and recalculates its expected action to refuse; the original pilot remains unchanged. Recalculated actions: 37 answer, 51 clarify, 32 refuse. Development/calibration/test splits contain 40 records each. Four lexical near-duplicate pairs were grouped within splits; there is no explicit base-request ID, so semantic leakage detection remains limited. The 20 human-authored examples p129–p148 are deferred, with no substitute examples generated. The 80 candidates remain AI-assisted, not human-authored.

The validation report shows schema, policy, and split checks passing. No Baseline 3 or new model inference was run. See `docs/week4_reviewed_benchmark_methodology.md`, `docs/week4_candidate_handoff.md`, and `results/validation/week4_reviewed_benchmark_validation.json`.

Recreate the reviewed copy and deterministic splits from the repository root with:

    PYTHONPATH=. .venv/bin/python scripts/finalize_week4_review.py

## Project structure

```text
.
├── configs/              # Experiment configuration
├── data/
│   ├── annotations/      # Independent submissions, adjudication, and templates
│   └── processed/        # Pilot benchmarks
├── docs/                 # Research workflow notes and milestone summary
├── results/              # Agreement and validation reports
├── src/
│   ├── benchmark/        # Schema, annotation, and agreement utilities
│   ├── evaluation/       # Evaluation scripts
│   └── models/           # Model client and decision baseline
├── check_benchmark.py    # Standalone benchmark validator
├── week1_freeze.yaml     # Frozen settings and rubric amendments
├── requirements.txt      # Canonical Python dependencies
└── README.md
```
