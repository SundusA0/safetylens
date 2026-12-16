# SafetyLens

**Retrospective machine learning for pharmacovigilance literature prioritization**

**[Watch the 62-second dashboard demo (MP4)](docs/dashboard-demo.mp4)** · [![Integrated software checks](https://github.com/SundusA0/safetylens/actions/workflows/release-check.yml/badge.svg?branch=main)](https://github.com/SundusA0/safetylens/actions/workflows/release-check.yml)

Can a lightweight text classifier surface publications linked to serious historical drug-safety reports earlier in a human review queue?

**65,648 BioDEX publications · 256,240 historical safety-report links · 19,377 held-out publications**

> **v2 research branch:** [separate human-labelled literature-screening study](research/experiment-015/README.md) and [external validation and regulatory relevance roadmap](docs/v2-validation-roadmap.md). These extensions do not alter the frozen v1 benchmark.

## Core contribution

1. **[Frozen benchmark (Experiment 001)](research/experiment-001/README.md):** TF-IDF logistic regression, five-fold grouped cross-validation and a later publication-year test cohort (2020–2022).
2. **[Calibration and uncertainty (Experiment 004)](research/experiment-004/findings.md):** exploratory probability calibration and conditional group-bootstrap uncertainty on development data, separate from the frozen test.

SQL label reconstruction, duplicate auditing and DuckDB reconciliation support reproducibility. The dashboard presents the archived evidence. Later FDA studies are feasibility extensions, not external model validation.

## Findings

**Original held-out test:** ROC-AUC **0.7565**; average precision **0.9719** versus a prevalence-only baseline of **0.9300**.

| Validation-selected recall target | Observed test recall | Queue prioritized | Random-order expected recall at equal queue share |
|---|---:|---:|---:|
| 95% | 94.92% | 93.39% | 93.39% |
| 99% | 98.89% | 98.23% | 98.23% |

High serious-linked prevalence (94.46% of the full cohort) limits prioritization gains. Neither cutoff met its nominal target on the frozen test; queue share is not measured labor savings. The random-order comparator is analytical, not a separate tuned threshold.

**[Frozen test metrics](research/experiment-001/metrics.json)** · [Calibration analysis](research/experiment-004/findings.md)

> **Research only.** Historical linked-report seriousness is not clinical severity, drug causality or a validated screening endpoint. Duplicate screening is incomplete and report information may lag publication. All articles require qualified human review; independent external validation, prospective utility and safe exclusion have not been demonstrated.

## Dashboard

[![SafetyLens dashboard preview](docs/dashboard-preview.png)](docs/dashboard-demo.mp4)

The [captioned MP4](docs/dashboard-demo.mp4) shows model evidence, calibration, cohort characteristics and integrity controls using archived aggregate outputs. No individual data or new model evaluation is shown.

**Stack:** Python, pandas, scikit-learn, SQLite, DuckDB, Parquet, FastAPI, JavaScript, pytest and Playwright.

**Verification:** [49 passing tests, Chromium smoke check, figure checks and pinned dependency checks](https://github.com/SundusA0/safetylens/actions/runs/49692991685) (one dependency deprecation warning; optional BigQuery integration excluded from the advisory scan).

## Reproducibility and supporting research

- [Original benchmark and data audit](research/experiment-001/README.md): pinned source revision and seven source-file hashes.
- [Local dashboard instructions](dashboard/README.md): run the read-only application without downloading the research corpus or training a model.
- [SQL reconciliation](warehouse/README.md): independent label and count verification.
- [Full research record and reproduction instructions](docs/research-record.md): supporting analyses, feasibility extensions and limitations.

## Data and licensing

Source: [BioDEX raw](https://huggingface.co/datasets/BioDEX/raw_dataset), with MEDLINE, FDA FAERS and PubMed Central provenance. The repository is public for technical inspection. A source-code reuse license is intentionally deferred while code licensing and the separate upstream data terms are reviewed. Raw publications, individual report records, identifiers and learned weights must not be redistributed. See [data usage and source terms](DATA_USAGE.md).

AI tools assisted with research planning, implementation, analysis summaries and documentation. Courtesy of the U.S. National Library of Medicine; no endorsement is implied and the historical resource does not reflect its most current or accurate data.

D'Oosterlinck et al. (2023). *BioDEX: Large-Scale Biomedical Adverse Drug Event Extraction for Real-World Pharmacovigilance*. Findings of EMNLP. [Paper](https://aclanthology.org/2023.findings-emnlp.896/).
