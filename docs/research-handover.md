# SafetyLens — research handover

15 December 2026. No external model evaluation is authorized. This guide describes the retrospective methods, archived results and limitations for technical review.

## What the project does

- Original question: can title/abstract features rank articles already linked to serious historical safety reports earlier in the review queue?
- Pipeline: pinned source files → SQLite case/version label reconstruction → connected-component grouping → temporal splits and grouped cross-validation → TF-IDF logistic regression → archived metrics.
- Main result: 0.7565 ROC-AUC and 0.9719 AP on the original held-out cohort; compare AP with the 0.9300 prevalence baseline. Both validation-selected high-recall thresholds missed target. Do not claim time savings.
- Development follow-up: class-weighted logistic, Complement NB and fixed keywords; ordinary logistic retained as a provisional candidate after calibration. Bootstrap intervals condition on fitted models and cutoffs.
- Engineering: independent DuckDB reconstruction and Parquet counts, read-only FastAPI application and aggregate evidence exports. BigQuery not executed.
- New FDA feasibility: 397,119 records processed; 1,238 provisional articles, 1,087 positive and 151 negative. No detected cross-source overlap under specified checks; not proof of independence. No external scores.

## Technical walkthrough

| Topic | Files | Question to answer in your own words |
|---|---|---|
| Target and cohort | safetylens.py, cohort.sql, schema.sql | Why is a positive any-serious report and a negative all explicitly non-serious? |
| Leakage | research_audit.py, compare_models.py | Why is a random article split insufficient? What does a SimHash screen miss? |
| Model | safetylens.py | How are TF-IDF and logistic regression fit within grouped folds? |
| Metrics | safetylens.py, Experiment 001 | Why does high AP not imply high clinical utility? What is the queue denominator? |
| Calibration | calibration_study.py | Why can sigmoid calibration improve Brier score without changing ranking? What do conditional intervals omit? |
| SQL | warehouse/build.py, warehouse/cohort.sql | How is cross-engine agreement checked? What does a count round trip not prove? |
| Interface | dashboard/evidence.py, dashboard/api.py | Why is evidence display different from a prediction service? |
| New source | external_pilot.py, doi_resolution.py, doi_full_audit.py, provisional_labels.py | Why do exact identifiers and one-quarter case records not establish a valid final label? |

Run the read-only dashboard and inspect the archived evidence. Run the unit tests in an appropriate environment. Read and explain the code before presenting implementation claims. AI-assisted research and implementation are disclosed in the README. No prospective human study was performed.

## Release scope

The benchmark and secondary screening study are retrospective research only. FDA results are provisional feasibility findings, not evidence of independent external model validation. External scoring and prospective workflow studies are outside this release. No private source records, learned weights, or individual scores are redistributed.
