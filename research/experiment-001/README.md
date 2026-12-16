# Experiment 001 — initial retrospective benchmark

Recorded 2026-12-15. Implementation commit: `60cbaf319d6fba49b88e2565e05d90d2343438a0`. Data revision and all seven file hashes are recorded in [audit.json](audit.json). These are the aggregate values printed by two successful GitHub Actions runs: [push](https://github.com/SundusA0/safetylens/actions/runs/49615866767) and [manual dispatch](https://github.com/SundusA0/safetylens/actions/runs/49616115561). Their audit and metrics JSON matched exactly; six unit tests passed in each. This repeats the same protocol and dataset, not an independent external validation.

## Research interpretation

65,648 publications linked to 256,240 historical safety report records; 62,012 positive article labels (94.46%); 19,377 held-out publications (2020–2022). The historical label is regulatory seriousness in linked reports, not drug causality, clinical severity or the relevance of arbitrary new literature.

| Metric | TF-IDF logistic regression | Prevalence baseline |
|---|---:|---:|
| Test average precision | 0.97190 | 0.92997 |
| Test ROC-AUC | 0.75653 | 0.50000 |
| Test Brier score | 0.06201 | 0.06571 |

Validation-selected 95% recall threshold prioritizes 93.394% of test articles and achieves 94.917% recall; 99% target prioritizes 98.230% and achieves 98.890% recall. Neither reaches its nominal recall target on the held-out set. The random-order expected recall at equal queue fraction is 93.394% and 98.230%, respectively. Retrospective fixed-recall analysis is descriptive and not a validated operating threshold. All articles remain available for human review. Do not equate queue fraction with labor saved. No clinical effectiveness or deployment claims.

## Audit questions before extending

- All 65,648 source rows were eligible, with no unknown label/year or cross-period groups; each split reports exactly one group per publication. These results are worth checking against source schema, missingness, duplicate PMID/DOI and safety report identifiers, version parsing, and near-duplicate text. They do not prove leakage is absent.
- Inspect changes in label prevalence and textual distribution by year and report type. Distinguish selection bias, label drift and covariate shift.
- Initial test results have now been viewed. Preserve them unchanged. Further method selection belongs on training/validation data only. A newly selected model requires a separate untouched evaluation corpus for confirmatory claims.

## Historical follow-up design (recorded at Experiment 001)

These were the original planning notes. Subsequent data-integrity, development-model, calibration, dashboard and screening studies are indexed in the [research record](../../docs/research-record.md). Independent external validation is outside the completed portfolio scope.

1. Audit cohort and label definitions, including manual inspection of public source records where permitted; document disagreements and missing metadata.
2. Compare the frozen initial model with predefined keyword and class-weighted or linear alternatives using training-side grouped/temporal validation only. Measure calibration, ranking quality, early recall and class-specific errors with uncertainty intervals. Do not tune to the original test.
3. Verify independently labeled corpus availability, compatibility and licensing before committing to an external evaluation. If none is suitable, report exploratory findings only.
4. Build a human-reviewed queue prototype only if the evidence warrants it. Prioritization must never silently discard records.

Research first: the scientific question, measurement, limitations and reproducibility determine scope, not resume keywords. Report null and negative findings. No invented results or unsupported impact estimates.
