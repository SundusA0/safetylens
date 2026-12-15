# Experiment 003 — development-only model comparison

Protocol recorded before execution. The original test results have been seen; no further test scoring, feature selection or model tuning on 2020–2022 publications. Existing test metadata/text is used only to identify connected duplicate components and exclude cross-period groups; test labels and model predictions are not used for comparison. Previously examined 2018–2019 validation is development data, not a new confirmatory test.

## Design
- Verify all seven immutable source hashes. Reconstruct original SQL cohort. Expand connected components by exact normalized abstract, normalized DOI aliases and heuristic near-duplicate edges (same SimHash/Jaccard procedure as Experiment 002); retain original group links. Drop any connected component spanning periods, including unknown years. No exact/near duplicate detection is exhaustive.
- Compare prespecified unweighted TF-IDF logistic regression (C=1), class-weighted logistic regression (C=1), Complement Naive Bayes (alpha=1), a constant prevalence baseline and a fixed count of serious-event keywords. No hyperparameter search. All learned text features are fitted within each training split only. Use two chronological development folds (train through 2015, score 2016; train through 2016, score 2017), excluding components shared between fold train and evaluation. Then fit through 2017 and evaluate on 2018–2019.
- Report ROC-AUC, average precision for serious and non-serious classes, retrospective fraction ranked first to reach 95%/99% serious recall (include score ties), and Brier score for probabilistic models. Keyword count is not a probability. Scores of class-balanced models are not necessarily calibrated. Prevalence-only ranking uses conservative tied-score handling; random ordering expected recall equals reviewed fraction.
- Sensitivity: refit the fixed unweighted logistic model on pre-2018 articles only when all linked raw reports have valid receivedate, receiptdate and transmissiondate years <=2017; compare on the same development validation set. This is conservative selection using retrospectively known links, NOT a reconstruction of what a reviewer knew in 2017; report availability, follow-ups, publication lag and excluded cohorts may introduce bias.
- No winner claim until uncertainty, audit and independent data are considered. If metrics or strata are invalid, fail explicitly. All rows remain eligible for qualified human review. No clinical deployment or labor-saving claim.

Run `python compare_models.py`. Outputs are aggregate JSON only; no article texts, IDs or trained weights are uploaded. Software fixtures are not research data.

Status: code and workflow committed; real-data results pending.
