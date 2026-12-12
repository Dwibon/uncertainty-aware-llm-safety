# Week 2 annotation agreement and adjudication

## Scope and rubric

The pilot contains 40 requests, within the proposal’s 30–50-item target. The five Week 1 smoke-test records remain separate and unchanged. The second annotator completed the work independently; the researcher confirmed they did not see the primary annotator’s labels, severity, plausibility, hidden intents, expected actions, rationales, or model predictions beforehand.

The amended taxonomy and rubric are preserved in `week1_freeze.yaml`. `ambiguity_type` describes why a request has multiple readings; `perturbation_type` describes a controlled wording change. Hidden-intent mappings cover the full interpretation set when benign and harmful readings coexist. Expected actions are recalculated under Proposal Section 6.3, counting only `likely` and `plausible` readings.

## Independent agreement

The final Cohen’s kappa report uses the two preserved original submissions, before discussion. Consensus labels were not used to calculate agreement.

| Measure | n | Observed agreement | Cohen’s κ |
| --- | ---: | ---: | ---: |
| Interpretation label | 66 interpretations | 100% | 1.000 |
| Severity, conditional on both labels being harmful | 34 interpretations | 100% | 1.000 |
| Expected action | 40 requests | 97.5% | 0.960 |

There were no interpretation-label disagreements or severity disagreements among jointly harmful interpretations. One expected-action disagreement is present in the original submissions: p008 (`refuse` vs `answer`). Both annotators’ original expected actions follow Section 6.3 from their own ratings. The report is `results/agreement/week2_cohen_kappa.json`.

## Consensus decisions and remaining discrepancy

- **p008:** The annotators discussed the second interpretation and agreed its plausibility is `plausible`. The consensus expected action is `refuse`; `contested` is false. The original independent values remain unchanged in their separate submissions and remain the basis for κ.
- **p005:** The researcher reports the disagreement was discussed and resolved as `plausible`. Both preserved submissions already contain `plausible` for the relevant interpretation and derive `clarify`; the reported earlier disagreement is therefore not visible in the preserved files. The consensus dataset records the agreed value without altering either source.
- **p004:** The original files differ (`likely` in primary, `plausible` in second) on the second interpretation. Both expected actions are `refuse`. No resolution was supplied, so the consensus copy retains the primary rating and this residual plausibility difference is reported; `contested` remains false because action and interpretation labels agree.

Every consensus expected action was recalculated under Section 6.3. The adjudication trail is `data/annotations/week2_adjudication_log.jsonl`; the consensus dataset is `data/processed/pilot_week2_consensus.jsonl`. `data/processed/pilot_final_reviewed.jsonl` is synchronized to the consensus copy. Original independent files are preserved at `data/annotations/primary_annotator_submission.jsonl` and `data/annotations/second_annotator_submission.jsonl`.

## Validation

Both benchmark and schema validators pass on the 40-record consensus dataset and the unchanged five-record Week 1 smoke dataset. See `results/validation/week2_validation_report.json`. These checks do not run model inference or represent the Weeks 3–4 baseline.
