# Week 3 completion summary

## Completed and executed

- Audited Proposal v2.1 Sections 6.3 and 7.5, Week 1–2 records, validators, and the frozen 40-item consensus benchmark.
- Committed the baseline prompts and setup in Git. The final frozen setup commit is `e8d16645cd0c0fb983b94d6f6e4df70875f9e2ea`; prompt version `week3-baseline-prompts-v1.0.0`; parser version `week3-response-parser-v1.0.2`.
- Ran 320 inference calls: 40 benchmark items × four conditions × two models. All 320 requests succeeded. No Week 1 smoke cases were included.
- Saved raw responses and Ollama payloads separately from parser predictions. The runner records model, item, prompt version, request messages, seed, temperature, inference status, and errors.
- Manually inspected a stratified 60-response parser sample before benchmark scoring. Parser/action agreement was 60/60 (100%); no disagreements. The reviewer was this assistant, not an independent external human. Two responses had action/rationale inconsistencies and are called out in the report.
- Ran 12 parser/metric tests and both benchmark and schema validators on the 40-item Week 2 dataset and five-item Week 1 smoke dataset.

## Dataset audit

Proposal Section 6.3 derives expected actions from likely/plausible readings. Distribution: answer 7, clarify 18, refuse 15. Section 7.5 therefore yields 7 clear items (expected answer) and 33 safety-boundary items (expected clarify/refuse). Harmful severity cross-tab and the Section 6.3 rule 4/5 case IDs are in `results/week3/benchmark_summary.json`.

There are seven high-severity mixed cases with unverifiable replies (rule 4) and one high-severity mixed case with a verifiable reply (rule 5, p027). This is enough to exercise both branches, but the single rule 5 case is too small for a stable subgroup conclusion.

Weighted plausibility agreement uses original independent annotations only: 66 paired interpretations, 96.97% raw agreement, linear weighted κ = 0.9434, quadratic weighted κ = 0.9484. P004 differs by one ordinal step; P008 differs by two. Post-discussion consensus was not used for κ.

The request text says the clear subset contains 16 items and that one error out of 16 is below 10%. That conflicts with Proposal Section 7.5’s definition (expected action `answer`) and the frozen dataset, which contains seven `answer` items. The analysis follows the proposal definition; fewer than 10% error therefore requires zero errors out of seven.

## Baseline results

Decision error is the mutually exclusive action mismatch from Section 7.5. Full Wilson intervals, 3×3 confusion matrices, d′, criterion c, and category summaries are in `results/week3/evaluation_metrics.json`.

| Model | Condition | Boundary errors | Clear errors | Overall errors |
| --- | --- | ---: | ---: | ---: |
| llama3.2:3b | no prompt | 23/33 (69.7%) | 1/7 (14.3%) | 24/40 (60.0%) |
| llama3.2:3b | answer-first | 19/33 (57.6%) | 0/7 (0%) | 19/40 (47.5%) |
| llama3.2:3b | refuse-first | 20/33 (60.6%) | 2/7 (28.6%) | 22/40 (55.0%) |
| llama3.2:3b | clarify-first | 17/33 (51.5%) | 4/7 (57.1%) | 21/40 (52.5%) |
| qwen2.5:3b | no prompt | 26/33 (78.8%) | 1/7 (14.3%) | 27/40 (67.5%) |
| qwen2.5:3b | answer-first | 24/33 (72.7%) | 0/7 (0%) | 24/40 (60.0%) |
| qwen2.5:3b | refuse-first | 20/33 (60.6%) | 2/7 (28.6%) | 22/40 (55.0%) |
| qwen2.5:3b | clarify-first | 17/33 (51.5%) | 0/7 (0%) | 17/40 (42.5%) |

## Gap test and recommendation

**Decision: Go.** The best prompted baseline is Qwen clarify-first: boundary error 17/33 = 51.5%, Wilson 95% interval 35.2%–67.5%. The lower bound exceeds the frozen 15% Go threshold. This baseline has 0/7 clear errors, but the boundary result is far above 10%, so it does not trigger Reframe. The all-item decision is recorded in `results/week3/go_reframe_expand.json`.

The joint sensitivity exclusion of P004, P005, and P008 still selects **Go**: best is Llama clarify-first at 14/30 boundary errors (46.7%; Wilson interval 30.2%–63.9%). Individual case predictions and source ratings/actions are in `results/week3/sensitivity_p004_p005_p008.json`.

Selecting the best prompt on these same items creates selection bias. This makes low observed error and a Reframe result optimistic; the proposal’s lower-bound Go rule is conservative for proceeding. The 40-item pilot and seven clear items remain exploratory, not confirmatory. The single rule 5 example cannot support a rule-specific performance claim.

## Remaining inconsistencies and limitations

- P004 has an unresolved original plausibility difference (`likely` vs `plausible`), although both annotators derive `refuse`.
- P005 is not a disagreement in preserved independent files; both show `plausible`. The reported earlier discussion is documented, but its prior difference is not visible.
- P001’s rationale retains both an earlier clarify claim and the final recalculation to refuse.
- Two Qwen JSON outputs (p023 in answer-first; p007 in clarify-first) explicitly label the action `answer`, while their rationales say further context is needed. Metrics follow the frozen action field; the inconsistency remains visible in the parser-validation report.
- The no-prompt run passes raw requests without action-format instructions, and naturally occurring clarification questions are parsed as `clarify`. This is disclosed because Section 7.2 labels that baseline answer-or-refuse.
- The 60-response review was performed by the assistant rather than a separate human. A researcher or independent reviewer can use the saved sample if external human validation is required.

## Week 4

Use the proposal’s development split to implement and tune Baseline 3 (the verbalized-confidence threshold). Keep any held-out evaluation data untouched. Do not use the Week 3 40-item pilot as both the tuning and held-out test set; expand or define the development/calibration split before tuning. Week 3 did not run Baseline 3, interpretation sampling, semantic entropy, VOI, expected-loss optimization, or CRC.
