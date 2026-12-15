# SafetyLens — research handover

15 December 2026. No external model evaluation is authorized. This guide is for the project owner's own technical review and discussion with prospective qualified collaborators. It is not evidence of personal authorship of every implementation or completed human verification.

## What the project does

- Original question: can title/abstract features rank articles already linked to serious historical safety reports earlier in the review queue?
- Pipeline: pinned source files → SQLite case/version label reconstruction → connected-component grouping → temporal splits and grouped cross-validation → TF-IDF logistic regression → archived metrics.
- Main result: 0.7565 ROC-AUC and 0.9719 AP on the original held-out cohort; compare AP with the 0.9300 prevalence baseline. Both validation-selected high-recall thresholds missed target. Do not claim time savings.
- Development follow-up: class-weighted logistic, Complement NB and fixed keywords; ordinary logistic retained as a provisional candidate after calibration. Bootstrap intervals condition on fitted models and cutoffs.
- Engineering: independent DuckDB reconstruction and Parquet counts, read-only FastAPI application and aggregate evidence exports. BigQuery not executed.
- New FDA feasibility: 397,119 records processed; 1,238 provisional articles, 1,087 positive and 151 negative. No detected cross-source overlap under specified checks; not proof of independence. No external scores.

## Technical walkthrough to complete personally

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
| Review | citation_review.py, Experiment 014 | Why must human decisions be independent, blinded and packet-bound? |

Run the read-only dashboard and inspect the archived evidence. Run the unit tests in an appropriate environment. Read and explain the code before presenting implementation claims. AI assistance was extensive and is disclosed in the manuscript; do not imply independent manual implementation or a completed human study.

## Decision gates for further scientific work

1. Discuss with a qualified pharmacovigilance or biomedical literature researcher whether the narrow endpoint is scientifically useful and whether appropriate data-handling approvals and independent review are available.
2. Obtain required approvals before preparing the local review packet. Two humans independently review 150 publications under the existing protocol. Do not upload raw citations or individual case records.
3. Fix an observation window and version/deletion/merge and citation-ascertainment rules; reassess cohort eligibility and label validity. Lock metrics, precision criteria and model before any external evaluation.
4. Evaluate once only if the scientific and governance gates pass; otherwise report the feasibility study as incomplete for external validation.
5. Owner reviews all claims, rights, AI disclosure, source-code licensing and historical exposure before public release.

The appropriate stopping point for automated research development is here until independent verification is arranged. The repository stays private.
