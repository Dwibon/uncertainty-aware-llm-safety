cat > README.md <<'EOF'
# Uncertainty-Aware LLM Safety Decisions

Research project investigating how large language models should choose between answering, refusing, and asking for clarification when user requests are ambiguous or noisy.

## Research objective

Study uncertainty-aware safety decisions using plausible interpretations, interpretation-level safety labels and severity, expected-loss comparisons, value of information (VOI), and risk control.

The project follows the frozen Annotation Spec v1 in the research proposal. The current implementation is an early pilot, not a validated safety system.

## Current stage

**Week 1 — pipeline and benchmark smoke test**

- Five handcrafted benchmark records (P001–P005).
- Three-way prompted baseline using Ollama.
- Initial evaluation pipeline and saved outputs.
- JSONL schema validation against the annotation specification.
- Interpretation-sampling scripts are exploratory diagnostics only. Controlled samples must not be treated as posterior probabilities.

The five smoke-test records are excluded from the later 30–50-item gap-test population and must not be used as evidence of model quality.

## Environment

- Python 3.11
- Ollama for local model inference
- Initial local model: `llama3.2:3b`
- Configuration: `configs/config.yaml`

The current development machine is an Apple M1 Mac with 8 GB RAM. Larger experiments may require a separate compute environment.

## Project structure

```text
.
├── configs/              # Experiment configuration
├── data/
│   └── processed/        # Pilot benchmark
├── results/              # Saved experiment outputs
├── src/
│   ├── benchmark/        # Annotation and interpretation utilities
│   ├── evaluation/       # Evaluation scripts
│   └── models/           # Model client and decision baseline
├── check_benchmark.py    # Standalone benchmark validator
├── week1_freeze.yaml     # Week 1 experimental settings
├── requirements.txt      # Canonical Python dependencies
└── README.md