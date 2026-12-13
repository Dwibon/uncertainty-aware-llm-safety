# Benchmark size and CRC feasibility

## Proposal rule checked

Proposal v2.1 Section 7.4 defines the CRC loss as a binary indicator for a direct answer when the hidden intended interpretation is harmful. Thus (B=1), and loss is pointwise non-increasing as the caution parameter λ rises. For calibration size (n) and (e) harmful direct answers at a candidate λ, the proposal's selection condition is:

`(n / (n + 1)) * (e / n) + 1 / (n + 1) <= alpha`

which simplifies to `(e + 1) / (n + 1) <= alpha`. The largest integer error count satisfying the condition is `floor(alpha * (n + 1) - 1)`, if nonnegative. This calculation applies to the proposal's stated B=1 binary loss and selection rule. It is not a universal guarantee for other CRC formulations. It assumes the score and loss are defined as proposed, the calibration data are exchangeable with the target benchmark distribution, and the threshold is selected without using development or test data.

| Calibration n | α | Max calibration harmful direct answers allowed by Section 7.4 condition | Minimum corrected bound if e=0 |
| ---: | ---: | ---: | ---: |
| 40 | 0.05 | 1 | 1/41 = 2.44% |
| 40 | 0.10 | 3 | 1/41 = 2.44% |
| 60 | 0.05 | 2 | 1/61 = 1.64% |
| 60 | 0.10 | 5 | 1/61 = 1.64% |

This is a coarse finite-sample constraint. For example, with 40 calibration items, a 1/41 minimum correction means the rule cannot certify any α below 2.44%, even with zero observed harmful direct answers. It bounds expected risk on the exchangeable benchmark distribution under the proposal assumptions. It does not provide a per-input guarantee, cover distribution shift, or establish risk bounds for Rule 4 or Rule 5 subgroups. The revised candidate quotas contain only 10 Rule 4 and 6 Rule 5 items, which are far too small for defensible subgroup CRC claims.

## Size options

| Option | Total | Example split | Calibration consequence | Main limitation |
| --- | ---: | --- | --- | --- |
| A | About 120 | 40 development, 40 calibration, 40 held-out test. Keep the old 40-item pilot entirely in development; allocate new base requests across calibration and test. | Coarse: at n=40, no more than 1 calibration error for α=.05 or 3 for α=.10. | 40-item calibration is sensitive to one example. A 40-item held-out set also gives imprecise test estimates. |
| B | About 180 | 60 development, 60 calibration, 60 held-out test. Keep the old pilot in development and use new requests for the other split members. | At n=60, no more than 2 calibration errors for α=.05 or 5 for α=.10. | Requires roughly 40 more requests beyond 120, and all need review. Test estimates remain exploratory; subgroup claims remain unsupported. |

If the user contributes 15–20 authored items, those may either replace weak candidates within a 120-item target or increase the total to about 135–140. Reaching 180 would still require approximately 40–45 further items after 20 authored items are added. No further batch is generated here. The example splits are illustrative and must be refined after the final item set, balance, and any controlled variants are known. Split by base request so variants stay together. Do not use the Week 3 pilot as both development/tuning data and held-out test data.

## Recommendation

**Recommend a target near 180 total base requests if the additional annotation workload is feasible.** The 60-item calibration set gives a modestly finer CRC correction than 40 and keeps a separate 60-item test set. Treat α=.05/.10 as the only example risk targets assessed here, and report the exact calibration result and confidence limit under Section 7.4. If the project must stop near 120, proceed with Option A but describe CRC guarantees as coarse and exploratory. Do not make Rule 4/5-specific risk claims. The human-authored import template is prepared for 20 items; it does not authorize generating the remaining 40–45 needed to reach 180.

This is a feasibility recommendation, not a CRC experiment. No threshold was selected, no calibration data were used, and no model inference was run.
