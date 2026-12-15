# Experiment 004 — calibration and conditional uncertainty

Prespecified exploratory follow-up, not independent validation. No new scoring of the frozen 2020–2022 test. Fit ordinary and balanced logistic on <=2017; use 2018 only to fit sigmoid calibration and select a 95% and 99% recall score cutoff for each uncalibrated/calibrated variant; assess those fixed cutoffs on 2019 only. Drop whole connected duplicate components crossing any of these periods (including original test). Test metadata/text is used only for group exclusion. No optimization on 2019. Since 2019 was already used in Experiment 003, results are descriptive.

Report AUROC, AP for each class, Brier, log loss, fixed ten-bin reliability summaries, ECE (sample-dependent), actual fixed-threshold recall, precision and priority queue fraction. Compare model rankings and probability scores separately; monotonic calibration should not substantially change ranking. Include prevalence-only reference. Bootstrap 1,000 replicates over 2019 connected components, paired across models; report percentile intervals for fixed-cutoff recall, queue fraction, Brier and balanced-minus-ordinary AUC and Brier. These intervals are conditional on fitted models and 2018 cutoffs; they omit retraining, threshold estimation uncertainty, temporal shift and selection bias. Do not use them as safety guarantees or multiple-comparison-adjusted inference. All records still require human review.

Capture package versions, platform, CPU and threadpool settings. Use a locked requirements file based on observed successful installations. Numerical variability may remain. No raw text, record IDs or model weights in artifacts.

Run: `python calibration_study.py`. Completed: see [findings](findings.md) and [aggregate output](calibration.json).
