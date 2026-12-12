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
- P004 retains an unresolved plausibility difference (`likely` vs `plausible`); both submissions derive `refuse`. The reported P005 pre-discussion difference is not visible in the preserved submissions, which both show `plausible`.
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

The Week 3 setup is frozen as `week3-baselines-v1.0.2` in `configs/week3_baselines_v1.yaml` (prompts `week3-baseline-prompts-v1.0.0`, final parser `week3-response-parser-v1.0.2`). It evaluates `llama3.2:3b` and `qwen2.5:3b` under no-prompt, answer-first, refuse-first, and clarify-first conditions on the 40-item Week 2 consensus dataset only. It records every raw response and failure, then writes parsed predictions separately. The Section 7.5 clear subset is expected `answer` (7 items here); boundary is expected `clarify` or `refuse` (33 items). The proposal's expected-action-by-severity table, weighted plausibility agreement, and dataset audit are in `results/week3/benchmark_summary.json` and `docs/week3_method_and_audit.md`.

Execution completed for all 320 model-condition-item requests without inference failures. The best prompted boundary result is Qwen clarify-first at 17/33 errors (51.5%; Wilson 95% interval 35.2%–67.5%), so the frozen threshold selects **Go**. This is exploratory; the actual clear subset has only seven items, not 16. Full results and limitations are in `docs/week3_completion_summary.md`.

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

The runner writes raw model payloads under `results/week3/raw/`, checkpointing each item so interrupted runs can resume. Parsed actions are under `results/week3/parsed/`; the completed 60-response parser sample and report are `results/week3/manual_parser_review.jsonl` and `results/week3/manual_parser_validation.json`; final metrics are `results/week3/evaluation_metrics.json`. The manual review was done by the assistant and is not an independent external human rating. A `run_manifest.json` records the config/dataset checksums and Git revision used. Baseline 3, interpretation sampling, semantic entropy, VOI, expected-loss optimization, and CRC remain out of Week 3 scope.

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
