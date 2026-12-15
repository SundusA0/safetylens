# SafetyLens — safety literature review prioritization

Research prototype for prioritizing **already safety-linked** biomedical publications, not a medical device or autonomous safety screening tool. All articles must still be reviewed by qualified humans. No affiliation with Klick or the BioDEX authors.

## Question
Can a lightweight supervised text classifier surface publications linked to serious drug safety reports earlier in a retrospective review queue? Evaluate the fraction reviewed before a specified recall, not purported time savings or drug causation. A lower-ranked item may still describe serious harm.

## Data and endpoint
Uses the authors' [BioDEX raw dataset](https://huggingface.co/datasets/BioDEX/raw_dataset) ([paper](https://aclanthology.org/2023.findings-emnlp.896/), [schema and licensing](https://github.com/KarelDO/BioDEX)). The published source contains 65,648 article records and >256,000 linked safety reports; these are source counts, not measured cohort sizes. Download all seven original gzip shards at revision `eedf569` (resolved to the full commit SHA at execution); store file SHA-256s in the audit. No redistribution of raw articles, safety reports or model weights in Git or CI artifacts.

The binary article-level label is 1 if any latest linked report has FDA seriousness code 1; 0 only if every latest linked report explicitly has code 2; otherwise unknown and excluded. Conflicting labels for the same case/version become unknown. Labels represent historical report classifications, not adjudicated causal links or clinical severity. Unknowns are not negatives. Articles without abstracts are excluded. Report IDs are retained locally solely for leakage control and never features. Features are title and abstract only.

## Explore verified results locally

From the repository root, create a virtual environment, install `dashboard/requirements.txt`, then run `python -m uvicorn dashboard.api:app --host 127.0.0.1 --port 8000`. Open http://127.0.0.1:8000/. No dataset download is needed to explore the archived aggregates. See [dashboard guide](dashboard/README.md).

## Run the research pipeline
Python 3.11 recommended.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python safetylens.py --audit-only  # optional inspection before fitting
python safetylens.py               # download, audit, fit and evaluate
```

The full run needs internet access, disk space for the original 305 MB compressed dataset and extracted/working files, and enough RAM for sparse text models. No paid cloud account needed. GitHub Actions runs the same commands and uploads only aggregate audit and metrics JSON files. Local model artifacts are excluded from Git.

## Locked initial protocol
- SQL: normalized article and report tables; window function for latest report version; CTEs, grouped aggregation and joins for labels.
- Group by connected components of identical normalized title/abstract, DOI and shared report IDs. Drop components spanning temporal splits; no group can cross train/validation/test. Near duplicates and missing cross-case identifiers remain possible.
- Publication-year splits: through 2017 train, 2018–2019 validation, 2020 onward test. Unknown dates excluded. Five-fold stratified grouped CV within training only. If any split/fold lacks both classes, stop and report; do not silently change split or fabricate data.
- TF-IDF (unigrams/bigrams) + regularized logistic regression, search C in {0.1,1,10} by mean training CV average precision; feature fitting occurs inside the pipeline. Compare against prevalence-only model.
- Select score cutoffs for 95% and 99% recall using validation only (include all score ties). Report actual fixed-cutoff test recall, precision and fraction of test records flagged for priority, plus retrospective fraction required to reach target recall. Retrospective curves are descriptive, not deployment thresholds. All records remain queued.
- Report average precision, ROC-AUC, Brier score, individual CV fold scores, class prevalence and excluded rows. Brier is an assessment of probabilistic scores, not proof of calibration. Calibration/reliability plots and grouped bootstrap intervals are follow-up work.
- Retrospective publication-year separation is not a prospective regulatory simulation: report dates and indexing dates can lag publication, and the historical corpus is selected by known safety report linkage. A deployment simulation needs as-of report availability, independently sampled literature and workflow validation.

## Status
The initial full-data benchmark completed twice on GitHub Actions on 2026-12-15. Both runs produced identical aggregate metrics and all six software tests passed. See [Experiment 001](research/experiment-001/README.md) for the fixed research record, exact aggregate outputs and limitations. The initial model has modest queue prioritization benefit in a strongly imbalanced, safety-linked cohort; the validation-selected thresholds did not reach their target recall on held-out data. No clinical, workflow time-saving or external generalizability claim. The local analytics warehouse has been verified; BigQuery execution, external validation and prospective evaluation remain outstanding. The original dashboard passed local macOS execution and CI; the refined dashboard passed API and Chromium tests. An unpublished manuscript draft is available for review. Research validity takes precedence over portfolio or recruitment goals.

## Follow-up experiments
- [Experiment 002 — integrity audit](research/experiment-002/findings.md): reconciled source counts and uncovered cross-period abstract duplicates and reporting-date limitations.
- [Experiment 003 — development comparison](research/experiment-003/findings.md): similar ranking performance for ordinary and balanced logistic; small numerical run-to-run variation remains unresolved.
- [Experiment 004 — calibration and uncertainty](research/experiment-004/findings.md): calibrated probability estimates, conditional bootstrap uncertainty and fixed-cutoff analysis completed.
- [Experiment 005 — external evidence feasibility](research/experiment-005/README.md): candidate review completed; compatible independent labeled data not yet verified.

- [Experiment 006 — analytics warehouse](research/experiment-006/README.md): verified SQL cross-engine reconciliation and local Parquet counts; authenticated BigQuery execution pending.
- [Experiment 007 — research dashboard and API](dashboard/README.md): interactive aggregate evidence explorer; original and refined API/browser checks passed.
- [Experiment 008 — research manuscript](research/experiment-008/README.md): unpublished technical report draft and evidence traceability; owner review and release checks pending.

## Release status

Private research prototype. See [release review](research/release-review.md), [data usage](DATA_USAGE.md) and [security boundaries](SECURITY.md). The original benchmark is manual-dispatch only. No public release or open-source license has been approved. Courtesy of the U.S. National Library of Medicine; this project is not endorsed by NLM and does not reflect its latest data.

## Files
- `safetylens.py`: download, audit, label, group, split, cross-validate, evaluate
- `schema.sql`, `cohort.sql`: relational source and cohort query
- `tests/test_pipeline.py`: software checks
- `.github/workflows/benchmark.yml`: full-data CI run

## Citation
D’Oosterlinck et al. (2023), BioDEX: Large-Scale Biomedical Adverse Drug Event Extraction for Real-World Pharmacovigilance, Findings of EMNLP. https://aclanthology.org/2023.findings-emnlp.896/
